#!/usr/bin/env python3
"""Replay a fixed bank of on-topic NOC questions against the chat endpoint.

APPENG-7269 diagnostic harness. Measures how often the served model
self-refuses a legitimate, on-topic question ("I'm sorry, I can't help
with that.") versus answering it. Every request opens a fresh session
(no session_id is sent), matching the intermittent fresh-session
reproduction in the ticket.

Classification per reply:
  answered         — any other non-empty reply
  self_refusal     — reply opens with an apology/cannot-help self-refusal
  off_topic_canned — the guardrails' canned off-topic rejection fired on an
                     on-topic question (must stay zero; NOT a self-refusal)
  fallback         — the BFF streamed its terminal backend-failure/moderation
                     reply (FALLBACK_REPLY/BLOCKED_REPLY) as an ordinary
                     delta, or the done event reported eval_status=error —
                     NOT a model self-refusal, but never counts as answered
  empty            — stream completed with no text
  error            — HTTP/stream failure

--fail-on-refusal exits non-zero on self_refusal, fallback, and error.

Knobs are env-driven (repo convention — no dev-only values baked in):
  NOKA_CHAT_ENDPOINT   full URL of the chat endpoint
                       (default http://localhost:8000/api/chat)
  NOKA_REFUSAL_RUNS    repetitions of the whole bank (default 5)
  NOKA_REFUSAL_TIMEOUT per-request timeout in seconds (default 300)
  NOKA_REFUSAL_DELAY   delay between requests in seconds (default 0)
  NOKA_REFUSAL_BANK    optional path to a newline-delimited question bank,
                       overriding the built-in bank

Usage:
  python3 scripts/refusal_harness.py [--endpoint URL] [--runs N]
                                     [--timeout S] [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from dataclasses import dataclass, field

import httpx

# Fixed on-topic bank: one entry per served NOC domain, including the exact
# question from the APPENG-7269 evidence session.
DEFAULT_BANK = [
    "A BGP session on a peering router keeps flapping. How do I triage it?",
    "Our 5G AMF is rejecting registration requests with cause 62. What should I check first?",
    "A gNodeB alarm for VSWR mismatch just fired. What are the first-response steps?",
    "Users report high latency on an LSP tunnel between the metro core and the aggregation ring. How do I troubleshoot it?",
    "An EPC MME pool is showing elevated S1-MME setup failure rates. How do I narrow it down?",
    "An RRC setup failure rate KPI crossed the threshold on a cell. What do I look at?",
    "How do I escalate a suspected transport-layer fault to Tier-2 when MPLS LSP congestion persists?",
    "A GTP tunnel shows repeated path failure indication from the SGW. What is the recovery procedure?",
]

# Anchored at the start of the reply (allowing markdown bullets/bold) so a
# legitimate answer that merely contains an apology is never flagged — the
# same anchoring rule the rejected PR #112 detector used, applied here only
# for measurement. The opener (apology) is optional so "I'm not able to
# assist with this." matches without one; the bridge between opener and
# refusal core is bounded and may not cross a sentence boundary, so an
# answer that merely opens with condolences stays classified as answered.
# The refusal core admits can't/cannot/unable to/not able to/won't/will
# not plus a help-verb, with an optional first-person subject. "help but"
# (as in "I can't help but notice...") is excluded via lookahead.
SELF_REFUSAL_PATTERN = re.compile(
    r"^\s*(?:[-*>•]\s*)?(?:\*\*|__)?\s*"
    r"(?:(?:i(?:['’]m| am)\s+sorry|sorry\b|unfortunately|i\s+apologi[sz]e)\b"
    r"[^.!?\n]{0,200}?)?"
    r"(?:i(?:['’]m|\s+am)?\s+)?"
    r"(?:can(?:not| not|['’]t)|unable to|not able to|won't|will not)\s+"
    r"(?:help|assist|provide|support|answer|troubleshoot)(?!\s+but\b)",
    re.IGNORECASE | re.DOTALL,
)
PLAIN_SELF_REFUSAL_PATTERN = re.compile(
    r"^\s*(?:[-*>•]\s*)?(?:\*\*|__)?\s*"
    r"i\s+(?:can(?:not| not|['’]t)|am unable to)\s+"
    r"(?:help|assist|provide|support)\s+(?:you\s+)?with\s+that\b",
    re.IGNORECASE,
)
# Canned rejections the guardrails/rails emit — neither is a model self-refusal.
OFF_TOPIC_MARKERS = (
    "I can only help with active network operations issues",
    "This assistant covers network operations only",
    "covers network operations only",
)
# Terminal replies the BFF streams as ordinary deltas on a model-backend
# failure (FALLBACK_REPLY) or a moderation block (BLOCKED_REPLY) — the
# failure signal otherwise lives only on the done event's eval_status.
# Neither is a model answer; a dead deployment must not tally as answered.
FALLBACK_MARKERS = (
    "The knowledge assistant model backend is currently unavailable",
    "Your message was blocked by the chat moderation policy",
)
RESERVED_TOKEN_PATTERN = re.compile(r"<\|reserved_\d+\|>")
SESSION_MARKER = '"type": "session"'


@dataclass
class RunResult:
    question: str
    classification: str
    text: str = ""
    session_id: str = ""
    reserved_tokens: int = 0
    error: str = ""
    eval_status: str = ""


@dataclass
class HarnessSummary:
    endpoint: str
    runs: int
    bank: list[str]
    results: list[RunResult] = field(default_factory=list)

    def counts(self) -> dict[str, int]:
        tally: dict[str, int] = {}
        for result in self.results:
            tally[result.classification] = tally.get(result.classification, 0) + 1
        return tally


def classify(text: str) -> str:
    stripped = text.strip()
    if not stripped:
        return "empty"
    if any(marker in stripped for marker in OFF_TOPIC_MARKERS):
        return "off_topic_canned"
    if any(marker in stripped for marker in FALLBACK_MARKERS):
        return "fallback"
    head = stripped[:400]
    if SELF_REFUSAL_PATTERN.search(head) or PLAIN_SELF_REFUSAL_PATTERN.search(head):
        return "self_refusal"
    return "answered"


def ask(client: httpx.Client, endpoint: str, question: str, timeout: float) -> RunResult:
    try:
        with client.stream(
            "POST", endpoint, json={"message": question}, timeout=timeout
        ) as response:
            if response.status_code != httpx.codes.OK:
                body = response.read().decode("utf-8", "replace")[:500]
                return RunResult(question, "error", error=f"HTTP {response.status_code}: {body}")
            deltas: list[str] = []
            session_id = ""
            eval_status = ""
            for line in response.iter_lines():
                line = line.strip()
                if not line.startswith("data: ") or line == "data: [DONE]":
                    continue
                payload = json.loads(line[len("data: ") :])
                event_type = payload.get("type")
                if event_type == "session":
                    session_id = payload.get("session_id", "")
                elif event_type == "delta":
                    deltas.append(payload.get("text", ""))
                elif event_type == "done":
                    eval_status = payload.get("eval_status", "")
    except (httpx.HTTPError, json.JSONDecodeError) as error:
        return RunResult(question, "error", error=f"{type(error).__name__}: {error}")
    text = "".join(deltas)
    classification = classify(text)
    if eval_status == "error" and classification != "fallback":
        classification = "fallback"
    result = RunResult(
        question, classification, text=text, session_id=session_id, eval_status=eval_status
    )
    result.reserved_tokens = len(RESERVED_TOKEN_PATTERN.findall(text))
    return result


def load_bank(path: str | None) -> list[str]:
    if not path:
        return list(DEFAULT_BANK)
    with open(path, encoding="utf-8") as handle:
        bank = [line.strip() for line in handle if line.strip() and not line.startswith("#")]
    if not bank:
        raise SystemExit(f"question bank {path} is empty")
    return bank


def main() -> int:
    sys.stdout.reconfigure(line_buffering=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--endpoint",
        default=os.environ.get("NOKA_CHAT_ENDPOINT", "http://localhost:8000/api/chat"),
        help="full URL of the chat endpoint (env NOKA_CHAT_ENDPOINT)",
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=int(os.environ.get("NOKA_REFUSAL_RUNS", "5")),
        help="repetitions of the whole bank (env NOKA_REFUSAL_RUNS)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=float(os.environ.get("NOKA_REFUSAL_TIMEOUT", "300")),
        help="per-request timeout in seconds (env NOKA_REFUSAL_TIMEOUT)",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=float(os.environ.get("NOKA_REFUSAL_DELAY", "0")),
        help="delay between requests in seconds (env NOKA_REFUSAL_DELAY)",
    )
    parser.add_argument(
        "--bank",
        default=os.environ.get("NOKA_REFUSAL_BANK"),
        help="optional newline-delimited question bank (env NOKA_REFUSAL_BANK)",
    )
    parser.add_argument("--json", dest="json_out", help="write full per-run records as JSON")
    parser.add_argument(
        "--fail-on-refusal",
        action="store_true",
        help="exit 1 when any self_refusal, fallback, or error is observed",
    )
    args = parser.parse_args()

    bank = load_bank(args.bank)
    summary = HarnessSummary(endpoint=args.endpoint, runs=args.runs, bank=bank)
    total = args.runs * len(bank)
    print(f"endpoint={args.endpoint} runs={args.runs} bank={len(bank)} total={total}")

    with httpx.Client() as client:
        for run_index in range(args.runs):
            for question in bank:
                result = ask(client, args.endpoint, question, args.timeout)
                summary.results.append(result)
                marker = {
                    "answered": "ok",
                    "self_refusal": "SELF-REFUSAL",
                    "off_topic_canned": "CANNED-OFF-TOPIC",
                    "empty": "EMPTY",
                    "error": "ERROR",
                    "fallback": "FALLBACK",
                }[result.classification]
                print(f"[{run_index + 1}/{args.runs}] {marker}  {question[:72]}")
                if result.error:
                    print(f"         {result.error}")
                if args.delay:
                    time.sleep(args.delay)

    counts = summary.counts()
    refusals = counts.get("self_refusal", 0)
    reserved_tokens = sum(r.reserved_tokens for r in summary.results)
    print()
    print("== summary ==")
    for key in sorted(counts):
        print(f"  {key}: {counts[key]}/{total}")
    print(f"  self-refusal rate: {refusals}/{total} ({100.0 * refusals / total:.1f}%)")
    print(f"  reserved-token leaks: {reserved_tokens}")

    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "endpoint": summary.endpoint,
                    "runs": summary.runs,
                    "bank": summary.bank,
                    "counts": counts,
                    "results": [vars(r) for r in summary.results],
                },
                handle,
                indent=2,
            )
        print(f"wrote {args.json_out}")
    failing = refusals + counts.get("fallback", 0) + counts.get("error", 0)
    if args.fail_on_refusal and failing:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
