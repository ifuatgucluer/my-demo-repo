from __future__ import annotations

import json
from pathlib import Path

import pytest

import ai_quiz_quality_analyzer as quality


QUESTIONS = [
    {"id": "q1", "topic": "history", "prompt": "When was the Republic of Turkey founded?", "difficulty": 0.4, "options": ["1923", "1919"]},
    {"id": "q2", "topic": "history", "prompt": "In which year was the Republic of Turkey founded?", "difficulty": 0.45, "options": ["1923", "1920"]},
    {"id": "q3", "topic": "science", "prompt": "What is the chemical symbol for water?", "difficulty": 0.3, "options": ["H2O", "CO2"]},
]


def test_find_similar_questions_flags_near_duplicates() -> None:
    pairs = quality.find_similar_questions(QUESTIONS, threshold=0.5)
    assert pairs
    assert {pairs[0]["left_id"], pairs[0]["right_id"]} == {"q1", "q2"}
    assert 0.5 <= pairs[0]["similarity"] <= 1.0


def test_quality_report_covers_topics_difficulty_and_flags() -> None:
    questions = QUESTIONS + [
        {"id": "q3", "topic": "science", "prompt": "short", "difficulty": 1.5, "options": ["only"]}
    ]
    report = quality.quality_report(questions, similarity_threshold=0.5)
    assert report["questions"] == 4
    assert report["topics"] == {"history": 2, "science": 2}
    assert report["difficulty"]["valid_values"] == 3
    assert report["quality_flags"]["has_metadata_issues"] is True
    issue_map = {item["id"]: item["issues"] for item in report["metadata_issues"]}
    assert "duplicate_id" in issue_map["q3"]
    assert "difficulty_out_of_range" in issue_map["q3"]
    assert "short_prompt" in issue_map["q3"]


def test_quality_rejects_invalid_similarity_threshold() -> None:
    with pytest.raises(ValueError, match="between 0 and 1"):
        quality.find_similar_questions(QUESTIONS, threshold=1.5)


def test_quality_cli_writes_json_report(tmp_path: Path) -> None:
    questions_path = tmp_path / "questions.json"
    output = tmp_path / "reports" / "quality.json"
    questions_path.write_text(json.dumps(QUESTIONS), encoding="utf-8")

    import sys
    old_argv = sys.argv
    sys.argv = [
        "ai_quiz_quality_analyzer.py",
        "--questions", str(questions_path),
        "--threshold", "0.5",
        "--output", str(output),
    ]
    try:
        quality.main()
    finally:
        sys.argv = old_argv

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["questions"] == 3
    assert payload["similar_question_pairs"]
