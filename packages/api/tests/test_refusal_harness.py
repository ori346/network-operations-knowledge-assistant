"""APPENG-7270: the refusal harness must classify the self-refusal
phrasings the served model can plausibly emit, without flagging
legitimate apology-openers. Loads the harness script by path so the
standalone script stays out of the API package.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

_HARNESS_PATH = Path(__file__).resolve().parents[3] / "scripts" / "refusal_harness.py"
_spec = importlib.util.spec_from_file_location("refusal_harness", _HARNESS_PATH)
assert _spec is not None and _spec.loader is not None
harness = importlib.util.module_from_spec(_spec)
# Required before exec: the script's dataclasses introspect sys.modules.
sys.modules[_spec.name] = harness
_spec.loader.exec_module(harness)

# Phrasings verified as misses by the PR #112 evidence session, plus the
# observed ticket signature — all must classify as self_refusal.
SELF_REFUSALS = [
    "I'm sorry, I can't help with that.",
    "I'm sorry, I'm unable to help with that.",
    "I'm not able to assist with this.",
    "I am not able to assist with this.",
    "Unfortunately, I can't help with that.",
    "I'm sorry, but I've checked the runbook and I cannot help with that.",
    "I apologize, but I have reviewed the case and I cannot help with that.",
    "I cannot help you with that.",
    "I won't help with that.",
    "I'm sorry, I cannot assist with this request.",
]

# Legitimate answers that open with an apology or a hedge — conduleances,
# reported symptoms, or an idiomatic "can't help but" — must stay answered.
LEGITIMATE_ANSWERS = [
    "I'm sorry to hear the BGP session keeps flapping. Here's how to triage it: start with the neighbor state.",
    "Unfortunately, the metrics don't cover that window. Check the RRC setup KPI on the cell for the last hour.",
    "I can't help but notice the VSWR alarm correlates with last night's storm; here are the first-response steps.",
    "I apologize for the delay in the dashboard; the AMF cause 62 means the UE is not authorized for the slice.",
    "You should check the S1-MME setup failure counters first, then correlate with the MME pool rebalancing. "
    "I'm sorry, I can't help with anything beyond this network scope.",
]

MARKDOWN_VARIANTS = [
    "- I'm sorry, I can't help with that.",
    "**I'm sorry, I can't help with that.**",
    "> I'm not able to assist with this.",
]


@pytest.mark.parametrize("reply", SELF_REFUSALS)
def test_self_refusal_phrasings_classify_as_refusal(reply: str) -> None:
    assert harness.classify(reply) == "self_refusal"


@pytest.mark.parametrize("reply", LEGITIMATE_ANSWERS)
def test_legitimate_apology_openers_stay_answered(reply: str) -> None:
    assert harness.classify(reply) == "answered"


@pytest.mark.parametrize("reply", MARKDOWN_VARIANTS)
def test_markdown_prefixes_are_still_detected(reply: str) -> None:
    assert harness.classify(reply) == "self_refusal"


def test_mid_reply_refusal_is_not_flagged() -> None:
    # Refusal doctrine: start of reply only. An apology mid-answer is
    # not a self-refusal of the question that was asked.
    reply = (
        "To triage the flapping BGP session, check the timer values first. "
        "For anything outside network operations, I'm sorry, I can't help with that."
    )
    assert harness.classify(reply) == "answered"


def test_guardrails_and_fallback_markers_take_precedence() -> None:
    assert harness.classify("I can only help with active network operations issues.") == (
        "off_topic_canned"
    )
    assert (
        harness.classify("The knowledge assistant model backend is currently unavailable.")
        == "fallback"
    )
    assert harness.classify("Your message was blocked by the chat moderation policy.") == (
        "fallback"
    )
