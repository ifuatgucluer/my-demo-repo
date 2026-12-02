from __future__ import annotations

import json
from pathlib import Path

import pytest

import ai_learning_coach as coach


HISTORY = [
    {"topic": "Tarih", "correct": False, "difficulty": 0.7, "seconds": 40},
    {"topic": "Tarih", "correct": False, "difficulty": 0.5, "seconds": 35},
    {"topic": "Fen", "correct": True, "difficulty": 0.4, "seconds": 12},
    {"topic": "Fen", "correct": True, "difficulty": 0.6, "seconds": 18},
    {"topic": "Fen", "correct": False, "difficulty": 0.8, "seconds": 45},
]


def test_analyze_history_detects_high_risk_topic_and_prioritizes_it() -> None:
    report = coach.analyze_history(HISTORY, slow_seconds=30)
    assert report["attempts"] == 5
    assert report["topics"]["Tarih"]["risk"] == "high"
    assert report["topics"]["Tarih"]["slow_attempts"] == 2
    assert report["study_plan"][0]["topic"] == "Tarih"
    assert report["study_plan"][0]["recommended_action"] == "reteach_concepts_and_practice_foundations"


def test_analyze_history_uses_string_boolean_and_rejects_invalid_data() -> None:
    report = coach.analyze_history([
        {"topic": "Science", "correct": "yes", "difficulty": 0.2},
        {"topic": "Science", "correct": "no", "difficulty": 0.4},
    ])
    assert report["topics"]["Science"]["accuracy"] == 0.5
    with pytest.raises(ValueError, match="between 0 and 1"):
        coach.analyze_history([{"topic": "Science", "correct": True, "difficulty": 2}])
    with pytest.raises(ValueError, match="requires topic"):
        coach.analyze_history([{"topic": "Science", "correct": True}])


def test_empty_history_and_slow_seconds_validation() -> None:
    assert coach.analyze_history([]) == {"attempts": 0, "topics": {}, "study_plan": []}
    with pytest.raises(ValueError, match="positive finite"):
        coach.analyze_history([], slow_seconds=0)


def test_coach_cli_writes_report(tmp_path: Path) -> None:
    history_path = tmp_path / "history.json"
    output = tmp_path / "reports" / "coach.json"
    history_path.write_text(json.dumps(HISTORY), encoding="utf-8")

    import sys
    old_argv = sys.argv
    sys.argv = [
        "ai_learning_coach.py",
        "--history", str(history_path),
        "--slow-seconds", "30",
        "--output", str(output),
    ]
    try:
        coach.main()
    finally:
        sys.argv = old_argv

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["attempts"] == 5
    assert payload["study_plan"]
