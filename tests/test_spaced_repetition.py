from __future__ import annotations

import json
from pathlib import Path

import pytest

import ai_spaced_repetition_scheduler as scheduler


HISTORY = [
    {"topic": "Tarih", "correct": False, "difficulty": 0.7},
    {"topic": "Tarih", "correct": True, "difficulty": 0.5},
    {"topic": "Fen", "correct": True, "difficulty": 0.4},
    {"topic": "Fen", "correct": True, "difficulty": 0.6},
]


def test_schedule_adjusts_intervals_and_creates_calendar() -> None:
    report = scheduler.build_schedule(HISTORY, start_date="2026-12-02", horizon_days=10)
    assert report["topics"]["Tarih"]["initial_interval_days"] == 2
    assert report["topics"]["Fen"]["initial_interval_days"] == 5
    assert report["calendar"]
    assert report["topics"]["Tarih"]["review_dates"][0] == "2026-12-04"


def test_schedule_error_reset_and_difficulty_adjustment() -> None:
    report = scheduler.build_schedule(
        [{"topic": "Math", "correct": False, "difficulty": 0.9}],
        start_date="2026-12-02",
        horizon_days=3,
    )
    assert report["topics"]["Math"]["initial_interval_days"] == 1
    assert report["topics"]["Math"]["reason"] == "error reset"
    assert report["topics"]["Math"]["review_dates"] == ["2026-12-03", "2026-12-05"]


def test_schedule_validates_history_and_dates() -> None:
    with pytest.raises(ValueError, match="requires topic"):
        scheduler.build_schedule([{"topic": "Math", "correct": True}])
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        scheduler.build_schedule([], start_date="tomorrow")
    with pytest.raises(ValueError, match="between 1 and 365"):
        scheduler.build_schedule([], horizon_days=0)


def test_scheduler_cli_writes_json(tmp_path: Path) -> None:
    history_path = tmp_path / "history.json"
    output = tmp_path / "reports" / "schedule.json"
    history_path.write_text(json.dumps(HISTORY), encoding="utf-8")

    import sys
    old_argv = sys.argv
    sys.argv = [
        "ai_spaced_repetition_scheduler.py",
        "--history", str(history_path),
        "--start-date", "2026-12-02",
        "--horizon-days", "10",
        "--output", str(output),
    ]
    try:
        scheduler.main()
    finally:
        sys.argv = old_argv

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["start_date"] == "2026-12-02"
    assert payload["calendar"]
