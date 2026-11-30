"""Tests for the composite promotion gate."""

import json
from pathlib import Path

import pytest
from evals.composite import (
    ACCURACY_WEIGHT,
    PASS_THRESHOLD,
    RAGAS_METRICS,
    composite_score,
    load_lm_eval_accuracy,
    load_ragas_scores,
)


def perfect_ragas() -> dict[str, float]:
    return {name: 1.0 for name in RAGAS_METRICS}


def test_composite_passes_at_threshold():
    # 0.5 * 0.4 + 0.5 * 1.0 lands exactly on the 0.70 threshold.
    report = composite_score(lm_eval_accuracy=0.4, ragas_scores=perfect_ragas())
    assert report["composite"] == pytest.approx(PASS_THRESHOLD)
    assert report["passed"] is True
    assert report["threshold"] == PASS_THRESHOLD


def test_composite_fails_below_threshold():
    low = {name: 0.5 for name in RAGAS_METRICS}
    report = composite_score(lm_eval_accuracy=0.5, ragas_scores=low)
    assert report["composite"] == pytest.approx(0.5)
    assert report["passed"] is False


def test_composite_weights_accuracy_and_ragas_equally():
    zero_ragas = {name: 0.0 for name in RAGAS_METRICS}
    report = composite_score(lm_eval_accuracy=1.0, ragas_scores=zero_ragas)
    assert report["composite"] == pytest.approx(ACCURACY_WEIGHT)


def test_composite_ignores_unknown_ragas_metrics():
    scores = perfect_ragas()
    scores["stray_metric"] = 0.0
    report = composite_score(lm_eval_accuracy=0.6, ragas_scores=scores)
    assert "stray_metric" not in report["metrics"]
    assert report["metrics"]["ragas_mean"] == 1.0


def test_composite_requires_known_ragas_metric():
    with pytest.raises(ValueError, match="at least one"):
        composite_score(lm_eval_accuracy=0.9, ragas_scores={"stray": 1.0})


def test_load_lm_eval_accuracy_averages_tasks(tmp_path: Path):
    results = {
        "results": {
            "telecom_qa": {"acc,none": 0.72, "acc_stderr,none": 0.06},
            "oranbench_qa": {"acc,none": 0.68},
        }
    }
    path = tmp_path / "results.json"
    path.write_text(json.dumps(results), encoding="utf-8")
    assert load_lm_eval_accuracy(str(path)) == pytest.approx(0.70)


def test_load_lm_eval_accuracy_accepts_bare_acc_key(tmp_path: Path):
    results = {"results": {"telecom_qa": {"acc": 0.8}}}
    path = tmp_path / "results.json"
    path.write_text(json.dumps(results), encoding="utf-8")
    assert load_lm_eval_accuracy(str(path)) == pytest.approx(0.8)


def test_load_lm_eval_accuracy_rejects_task_without_metric(tmp_path: Path):
    path = tmp_path / "results.json"
    path.write_text(json.dumps({"results": {"telecom_qa": {}}}), encoding="utf-8")
    with pytest.raises(ValueError, match="no accuracy metric"):
        load_lm_eval_accuracy(str(path))


def test_load_ragas_scores_filters_to_known_metrics(tmp_path: Path):
    path = tmp_path / "ragas.json"
    path.write_text(json.dumps({"faithfulness": 0.9, "extra": 1.0}), encoding="utf-8")
    assert load_ragas_scores(str(path)) == {"faithfulness": 0.9}
