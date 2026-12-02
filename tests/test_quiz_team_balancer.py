from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

import ai_quiz_team_balancer as balancer


STUDENTS = [
    {"student_id": "A", "mastery": {"history": 0.95, "science": 0.35, "math": 0.45}},
    {"student_id": "B", "mastery": {"history": 0.40, "science": 0.95, "math": 0.45}},
    {"student_id": "C", "mastery": {"history": 0.45, "science": 0.40, "math": 0.95}},
    {"student_id": "D", "mastery": {"history": 0.70, "science": 0.65, "math": 0.60}},
    {"student_id": "E", "mastery": {"history": 0.60, "science": 0.75, "math": 0.55}},
    {"student_id": "F", "mastery": {"history": 0.55, "science": 0.60, "math": 0.75}},
]


def test_build_teams_creates_equal_teams_and_topic_coverage() -> None:
    report = balancer.build_teams(STUDENTS, n_teams=2, team_size=3)
    assert len(report["teams"]) == 2
    assert all(team["metrics"]["size"] == 3 for team in report["teams"])
    assert sorted(member for team in report["teams"] for member in team["members"]) == ["A", "B", "C", "D", "E", "F"]
    assert all(team["metrics"]["coverage_count"] >= 2 for team in report["teams"])
    assert report["team_balance_gap"] >= 0


def test_balancer_accepts_long_form_csv(tmp_path: Path) -> None:
    path = tmp_path / "students.csv"
    rows = [{"student_id": student["student_id"], "topic": topic, "mastery": score}
            for student in STUDENTS[:4] for topic, score in student["mastery"].items()]
    pd.DataFrame(rows).to_csv(path, index=False)
    loaded = balancer.read_students(path)
    assert len(loaded) == 4
    assert loaded[0]["mastery"]["history"] == 0.95


def test_balancer_rejects_invalid_profiles_and_capacity() -> None:
    with pytest.raises(ValueError, match="between 0 and 1"):
        balancer.build_teams([{"student_id": "A", "mastery": {"math": 2}}], n_teams=1, team_size=1)
    with pytest.raises(ValueError, match="At least 3 students"):
        balancer.build_teams(STUDENTS[:2], n_teams=1, team_size=3)
    with pytest.raises(ValueError, match="Duplicate student_id"):
        balancer.build_teams([STUDENTS[0], STUDENTS[0]], n_teams=1, team_size=2)


def test_balancer_cli_writes_json(tmp_path: Path) -> None:
    students = tmp_path / "students.json"
    output = tmp_path / "reports" / "teams.json"
    students.write_text(json.dumps(STUDENTS), encoding="utf-8")

    import sys
    old_argv = sys.argv
    sys.argv = [
        "ai_quiz_team_balancer.py",
        "--students", str(students),
        "--teams", "2",
        "--team-size", "3",
        "--output", str(output),
    ]
    try:
        balancer.main()
    finally:
        sys.argv = old_argv

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["n_teams"] == 2
    assert len(payload["teams"]) == 2
