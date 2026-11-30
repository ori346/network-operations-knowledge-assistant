"""Tests for the shipped noc_questions.jsonl fixtures."""

from pathlib import Path

import pytest
from evals.fixtures import DEFAULT_QUESTIONS_PATH, REQUIRED_FIELDS, load_questions

EXPECTED_TOTAL = 20
EXPECTED_UNANSWERABLE = 3

KNOWN_RUNBOOK_PREFIXES = ("RB-ALM-", "RB-IP-TRAN-", "RB-RAN-", "RB-CORE-", "RB-ESC-")


def test_shipped_fixtures_load():
    questions = load_questions()
    assert len(questions) == EXPECTED_TOTAL


def test_shipped_fixture_shape():
    for question in load_questions():
        for field in REQUIRED_FIELDS:
            assert question[field] is not None or field == "source_runbooks"
        assert isinstance(question["unanswerable"], bool)
        assert question["question"].endswith("?")
        if question["unanswerable"]:
            assert question["source_runbooks"] == []
        else:
            assert question["source_runbooks"], f"{question['id']} lacks source runbooks"
            for runbook_id in question["source_runbooks"]:
                assert runbook_id.startswith(KNOWN_RUNBOOK_PREFIXES)


def test_shipped_unanswerable_count():
    unanswerable = [q for q in load_questions() if q["unanswerable"]]
    assert len(unanswerable) == EXPECTED_UNANSWERABLE


def test_missing_field_raises(tmp_path: Path):
    bad = tmp_path / "bad.jsonl"
    bad.write_text('{"id": "x", "question": "q?"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="missing fields"):
        load_questions(bad)


def test_duplicate_ids_raise(tmp_path: Path):
    bad = tmp_path / "dup.jsonl"
    row = '{"id": "x", "question": "q?", "ground_truth": "g", "domain": "d", "unanswerable": false}'
    bad.write_text(f"{row}\n{row}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate question ids"):
        load_questions(bad)


def test_default_path_points_at_shipped_file():
    assert DEFAULT_QUESTIONS_PATH.name == "noc_questions.jsonl"
    assert DEFAULT_QUESTIONS_PATH.exists()
