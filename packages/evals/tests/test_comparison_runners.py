"""Regression coverage for artifact preflight and comparison evidence."""

import json
from uuid import uuid4

import pytest
from evals import pipeline_inputs
from evals.collect import _parse_rag_events
from evals.composite import RAGAS_METRICS
from evals.score import _score_rag


def test_training_only_preflight_omits_comparison_prerequisites(tmp_path):
    inputs, evaluate = tmp_path / "manifest", tmp_path / "evaluate"
    run_id = str(uuid4())
    assert (
        pipeline_inputs.main(
            [
                "--run-id",
                run_id,
                "--base-model",
                "some/model",
                "--dataset-s3-key",
                "datasets/completed.jsonl",
                "--output",
                str(inputs),
                "--evaluate-output",
                str(evaluate),
            ]
        )
        == 0
    )
    assert evaluate.read_text() == "false"
    assert json.loads(inputs.read_text())["run_id"] == run_id


def test_preflight_reports_missing_candidate_scratch_before_judge_probe(tmp_path, capsys):
    valid_budget = {"nvidia.com/gpu": 1, "ephemeral-storage": "32Gi"}
    resources = {
        "base": {"requests": valid_budget, "limits": valid_budget},
        "candidate": {"requests": valid_budget, "limits": {"nvidia.com/gpu": 1}},
    }
    assert (
        pipeline_inputs.main(
            [
                "--run-id",
                str(uuid4()),
                "--base-model",
                "some/model",
                "--serving-resources-json",
                json.dumps(resources),
                "--output",
                str(tmp_path / "manifest"),
                "--evaluate-output",
                str(tmp_path / "evaluate"),
            ]
        )
        == 1
    )
    assert "candidate.limits.ephemeral-storage" in capsys.readouterr().err


@pytest.mark.parametrize("evidence_id", [None, "another-request"])
def test_rag_requires_matching_completed_retrieval_evidence(evidence_id):
    request_id = str(uuid4())
    events = [{"type": "delta", "text": "Check the peer"}]
    if evidence_id is not None:
        events.append(
            {"type": "eval_evidence", "request_id": evidence_id, "retrieved_contexts": []}
        )
    events.append(
        {"type": "done", "request_id": request_id, "deps": {"status": "ok"}, "eval_status": "ok"}
    )
    with pytest.raises(ValueError, match="evidence"):
        _parse_rag_events((f"data: {json.dumps(event)}" for event in events), request_id)


def test_ragas_preserves_empty_contexts_in_denominator(monkeypatch):
    monkeypatch.setattr(
        "evals.score._ragas_evaluate",
        lambda records, judge, embedding: [dict.fromkeys(RAGAS_METRICS, 1.0)],
    )
    fixtures = [
        {"id": fixture_id, "question": "Q", "ground_truth": "A", "unanswerable": False}
        for fixture_id in ("answered", "missed")
    ]
    answers = {
        ("noc", "answered"): {"answer": "A", "status": "ok", "retrieved_contexts": ["C"]},
        ("noc", "missed"): {"answer": "Nothing found", "status": "ok", "retrieved_contexts": []},
    }
    evidence = _score_rag(fixtures, answers, {}, {})
    assert evidence["means"] == dict.fromkeys(RAGAS_METRICS, 0.5)
    assert evidence["scored_counts"] == dict.fromkeys(RAGAS_METRICS, 2)


def test_judge_cannot_resolve_to_candidate_service():
    judge = {"url": "http://candidate.namespace.svc:80/v1", "model": "other/model"}
    with pytest.raises(ValueError, match="independent"):
        pipeline_inputs.verify_independent_judge(
            judge,
            "student/model",
            ["http://candidate"],
            ["student/model"],
        )
