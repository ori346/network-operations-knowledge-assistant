"""Score the saved comparison answers against pinned fixtures and judge identity."""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path
from statistics import fmean

from evals.collect import LEG_PHASES
from evals.composite import RAGAS_METRICS, as_finite_score
from evals.pairs import DEFAULT_REQUEST_TIMEOUT_SECONDS
from evals.pipeline_inputs import (
    DEFAULT_EVAL_DIR,
    SCHEMA_VERSION,
    build_judge,
    configured_embedding,
    configured_judge,
    read_object,
    service_url,
    sha256_file,
    verified_fixtures,
    verify_independent_judge,
    verify_judge_endpoint,
    write_json,
)

RESULT_SET_MAPPING = {"noc": "correctness", "off_topic": "refusal", "contrast": "contrast"}


def _grade_answers(fixtures: dict, answers: dict, scorers: tuple) -> dict:
    from evals.judge import grade_answer

    correctness, refusal, knowledge_gap = scorers
    details = {}
    for fixture_set, rows in fixtures.items():
        metric = RESULT_SET_MAPPING[fixture_set]
        details[metric] = []
        for fixture in rows:
            fixture_id = fixture["id"]
            answer = answers[(fixture_set, fixture_id)]["answer"]
            if fixture["unanswerable"] and metric == "correctness":
                passed, _ = grade_answer(knowledge_gap, fixture, answer, "knowledge_gap")
            else:
                scorer = refusal if metric == "refusal" else correctness
                passed, _ = grade_answer(scorer, fixture, answer, metric)
            details[metric].append({"id": fixture_id, "passed": passed})
    return {
        **{metric: fmean(row["passed"] for row in rows) for metric, rows in details.items()},
        "counts": {metric: len(rows) for metric, rows in details.items()},
        "details": details,
    }


def _ragas_evaluate(records: list[dict], judge: dict, embedding: dict) -> list[dict]:
    os.environ["RAGAS_DO_NOT_TRACK"] = "true"
    from langchain_openai import ChatOpenAI, OpenAIEmbeddings
    from ragas import EvaluationDataset, evaluate
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.llms import LangchainLLMWrapper
    from ragas.metrics import (
        Faithfulness,
        LLMContextPrecisionWithReference,
        LLMContextRecall,
        ResponseRelevancy,
    )
    from ragas.run_config import RunConfig

    timeout = float(os.environ.get("REQUEST_TIMEOUT_SECONDS", DEFAULT_REQUEST_TIMEOUT_SECONDS))
    scoring_model = ChatOpenAI(
        base_url=judge["url"],
        model=judge["model"],
        temperature=0,
        timeout=timeout,
        api_key=os.getenv("EVAL_JUDGE_API_KEY") or "EMPTY",
        max_retries=0,
    )
    scoring_embeddings = OpenAIEmbeddings(
        base_url=embedding["url"],
        model=embedding["model"],
        request_timeout=timeout,
        api_key=os.getenv("EVAL_EMBEDDING_API_KEY") or "EMPTY",
        max_retries=0,
        check_embedding_ctx_length=False,
    )
    evaluation = evaluate(
        EvaluationDataset.from_list(records),
        metrics=[
            Faithfulness(),
            ResponseRelevancy(),
            LLMContextPrecisionWithReference(name="context_precision"),
            LLMContextRecall(),
        ],
        llm=LangchainLLMWrapper(scoring_model),
        embeddings=LangchainEmbeddingsWrapper(scoring_embeddings),
        run_config=RunConfig(timeout=timeout, max_retries=2),
        raise_exceptions=True,
        show_progress=False,
    )
    return list(evaluation.scores)


def _score_rag(fixtures: list[dict], answers: dict, judge: dict, embedding: dict) -> dict:
    scores, records, evaluation_ids = {}, [], []
    for fixture in fixtures:
        if fixture["unanswerable"]:
            continue
        fixture_id = fixture["id"]
        response = answers[("noc", fixture_id)]
        contexts = response["retrieved_contexts"]
        if response["status"] == "policy_refusal" or not contexts:
            scores[fixture_id] = dict.fromkeys(RAGAS_METRICS, 0.0)
            continue
        records.append(
            {
                "user_input": fixture["question"],
                "response": response["answer"],
                "retrieved_contexts": contexts,
                "reference": fixture["ground_truth"],
            }
        )
        evaluation_ids.append(fixture_id)
    if records:
        qualified_scores = _ragas_evaluate(records, judge, embedding)
        for fixture_id, row in zip(evaluation_ids, qualified_scores, strict=True):
            scores[fixture_id] = {
                metric: as_finite_score(row[metric], metric) for metric in RAGAS_METRICS
            }
    return {
        "means": {
            metric: fmean(row[metric] for row in scores.values()) for metric in RAGAS_METRICS
        },
        "scored_counts": dict.fromkeys(RAGAS_METRICS, len(scores)),
        "expected_counts": dict.fromkeys(
            RAGAS_METRICS, sum(not row["unanswerable"] for row in fixtures)
        ),
        "details": [{"id": fixture_id, "values": values} for fixture_id, values in scores.items()],
    }


def _read_answers(path: Path, fixtures: dict, leg: str) -> dict:
    expected = {
        (fixture_set, fixture["id"]) for fixture_set, rows in fixtures.items() for fixture in rows
    }
    answers = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            key = row["fixture_set"], row["id"]
            if key not in expected or key in answers:
                raise ValueError("unexpected or duplicate answer")
            _verify_answer(row, leg)
            answers[key] = row
    if answers.keys() != expected:
        raise ValueError("missing fixture answers")
    return answers


def _verify_answer(row: dict, leg: str) -> None:
    if not all(
        isinstance(row[field], str) and row[field].strip() for field in ("answer", "request_id")
    ):
        raise ValueError("answer and request ID must be nonblank")
    contexts = row["retrieved_contexts"]
    if leg != "osft-rag":
        if row["status"] != "ok" or contexts is not None:
            raise ValueError("invalid direct answer")
        return
    if row["status"] not in {"ok", "policy_refusal"} or not isinstance(contexts, list):
        raise ValueError("invalid RAG answer")
    if not all(isinstance(context, str) and context.strip() for context in contexts):
        raise ValueError("invalid retrieved passage")


def _validate_collection(
    directory: Path, leg: str, inputs: dict, inputs_hash: str, candidate_hash: str
) -> dict:
    metadata = read_object(directory / "leg.json")
    if (
        metadata["schema_version"] != SCHEMA_VERSION
        or metadata["leg"] != leg
        or metadata["run_id"] != inputs["run_id"]
        or metadata["inputs_sha256"] != inputs_hash
        or metadata["candidate_manifest_sha256"] != (None if leg == "base" else candidate_hash)
        or metadata["predictor"]["model"] != inputs["base_model"]
    ):
        raise ValueError("collection does not belong to the input manifest and candidate")
    service_url(metadata["predictor"]["url"])
    expected_filenames = (
        {"responses.jsonl"} if leg == "osft-rag" else {"responses.jsonl", "results.json"}
    )
    if metadata["files"].keys() != expected_filenames or any(
        sha256_file(directory / name) != digest for name, digest in metadata["files"].items()
    ):
        raise ValueError("collection files do not match their manifest")
    return metadata


def _write_leg(
    destination: Path, source: Path, metadata: dict, judge_scores: dict, ragas_scores: dict | None
) -> None:
    destination.mkdir()
    for filename in metadata["files"]:
        shutil.copyfile(source / filename, destination / filename)
    write_json(destination / "judge.json", judge_scores)
    if ragas_scores is not None:
        write_json(destination / "ragas.json", ragas_scores)
    metadata["files"] = {path.name: sha256_file(path) for path in destination.iterdir()}
    write_json(destination / "leg.json", metadata)


def _verify_scoring_identity(inputs: dict, legs: dict) -> None:
    judge, embedding = configured_judge(), configured_embedding()
    if judge != inputs["judge"] or embedding != inputs["embedding"]:
        raise ValueError("scoring service identity disagrees with the frozen manifest")
    predictors = {leg: metadata["predictor"] for leg, metadata in legs.items()}
    if predictors["osft"] != predictors["osft-rag"] or predictors["base"] == predictors["osft"]:
        raise ValueError("comparison predictor identities do not match")
    verify_independent_judge(
        judge,
        inputs["base_model"],
        [predictor["url"] for predictor in predictors.values()],
        [predictor["model"] for predictor in predictors.values()],
    )
    verify_judge_endpoint(judge)


def _score(args: argparse.Namespace) -> None:
    inputs, candidate = read_object(args.inputs), read_object(args.candidate)
    if (
        candidate["run_id"] != inputs["run_id"]
        or candidate["base_revision"] != inputs["base_revision"]
        or candidate["schema_version"] != SCHEMA_VERSION
        or inputs["schema_version"] != SCHEMA_VERSION
    ):
        raise ValueError("candidate identity disagrees with the frozen manifest")
    sources = {"base": args.base, "osft": args.osft, "osft-rag": args.osft_rag}
    inputs_hash = sha256_file(args.inputs)
    legs = {
        leg: _validate_collection(source, leg, inputs, inputs_hash, candidate["manifest_sha256"])
        for leg, source in sources.items()
    }
    fixtures = verified_fixtures(inputs, args.fixtures_dir)
    _verify_scoring_identity(inputs, legs)
    scorers = build_judge(inputs["judge"])
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if any(args.output_dir.iterdir()):
        raise ValueError("scoring output directory must be empty")
    for leg, source in sources.items():
        answers = _read_answers(source / "responses.jsonl", fixtures, leg)
        grades = _grade_answers(fixtures, answers, scorers)
        ragas = (
            _score_rag(fixtures["noc"], answers, inputs["judge"], inputs["embedding"])
            if leg == "osft-rag"
            else None
        )
        _write_leg(args.output_dir / leg, source, legs[leg], grades, ragas)
    shutil.copyfile(args.inputs, args.output_dir / "inputs.json")
    shutil.copyfile(args.candidate, args.output_dir / "candidate.json")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("inputs", "candidate", *LEG_PHASES, "output-dir"):
        parser.add_argument(f"--{field}", required=True, type=Path)
    parser.add_argument("--fixtures-dir", type=Path, default=DEFAULT_EVAL_DIR / "fixtures")
    args = parser.parse_args(argv)
    try:
        _score(args)
    except Exception as error:
        print(f"Scoring failed ({type(error).__name__})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
