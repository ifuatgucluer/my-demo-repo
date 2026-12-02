from __future__ import annotations

import json
from pathlib import Path

import pytest

import ai_adaptive_quiz_engine as quiz


QUESTIONS = [
    {"id": "geo-1", "topic": "geography", "prompt": "Q1", "difficulty": 0.45},
    {"id": "geo-2", "topic": "geography", "prompt": "Q2", "difficulty": 0.8},
    {"id": "history-1", "topic": "history", "prompt": "Q3", "difficulty": 0.5},
]


def test_estimate_mastery_updates_beta_posterior() -> None:
    mastery = quiz.estimate_mastery([
        {"topic": "geography", "correct": True},
        {"topic": "geography", "correct": False},
        {"topic": "history", "correct": "yes", "weight": 3},
    ])
    assert mastery["geography"]["mastery"] == 0.5
    assert mastery["geography"]["observations"] == 2.0
    assert mastery["history"]["mastery"] == 0.8
    assert mastery["geography"]["uncertainty"] > mastery["history"]["uncertainty"]


def test_build_session_prioritizes_uncertainty_and_diverse_topics() -> None:
    result = quiz.build_session(
        QUESTIONS,
        [{"topic": "geography", "correct": True}, {"topic": "geography", "correct": True}],
        n_questions=2,
    )
    selected = result["questions"]
    assert len(selected) == 2
    assert {question["topic"] for question in selected} == {"geography", "history"}
    assert all("selection_reason" in question for question in selected)
    assert result["selection_policy"].startswith("uncertainty")


def test_build_session_skips_already_asked_questions() -> None:
    result = quiz.build_session(QUESTIONS, [], n_questions=3, already_asked={"history-1"})
    assert "history-1" not in {question["id"] for question in result["questions"]}


def test_question_validation_and_bad_history() -> None:
    with pytest.raises(ValueError, match="difficulty"):
        quiz.score_question({"id": "x", "topic": "t", "prompt": "x", "difficulty": 2}, {})
    with pytest.raises(ValueError, match="must contain topic and correct"):
        quiz.estimate_mastery([{"topic": "history"}])


def test_quiz_cli_writes_json_report(tmp_path: Path) -> None:
    questions = tmp_path / "questions.json"
    history = tmp_path / "history.json"
    output = tmp_path / "reports" / "session.json"
    questions.write_text(json.dumps(QUESTIONS), encoding="utf-8")
    history.write_text(json.dumps([{ "topic": "geography", "correct": False }]), encoding="utf-8")

    import sys
    old_argv = sys.argv
    sys.argv = [
        "ai_adaptive_quiz_engine.py",
        "--questions", str(questions),
        "--history", str(history),
        "--n-questions", "2",
        "--output", str(output),
    ]
    try:
        quiz.main()
    finally:
        sys.argv = old_argv

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert len(payload["questions"]) == 2
    assert "mastery" in payload
