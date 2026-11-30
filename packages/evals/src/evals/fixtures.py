"""Load and validate the hand-written NOC question fixtures."""

import json
from pathlib import Path

REQUIRED_FIELDS = ("id", "question", "ground_truth", "domain", "unanswerable")

DEFAULT_QUESTIONS_PATH = Path(__file__).parents[2] / "ragas" / "noc_questions.jsonl"


def load_questions(path: str | Path | None = None) -> list[dict]:
    """Load noc_questions.jsonl, validating required fields and unique ids."""
    path = Path(path) if path else DEFAULT_QUESTIONS_PATH
    questions = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            row = json.loads(line)
            missing = [field for field in REQUIRED_FIELDS if field not in row]
            if missing:
                raise ValueError(f"{path}:{line_number} missing fields {missing}")
            questions.append(row)
    ids = [question["id"] for question in questions]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path}: duplicate question ids")
    return questions
