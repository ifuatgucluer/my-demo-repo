from __future__ import annotations

import json
from pathlib import Path

import pytest

import ai_quiz_tournament_simulator as simulator


TEAMS = [
    {"team_id": "Red", "mastery": {"history": 0.9, "science": 0.5}},
    {"team_id": "Blue", "mastery": {"history": 0.4, "science": 0.9}},
]
QUESTIONS = [
    {"id": "q1", "topic": "history", "difficulty": 0.3, "points": 2},
    {"id": "q2", "topic": "science", "difficulty": 0.6, "points": 1},
    {"id": "q3", "topic": "history", "difficulty": 0.8, "points": 1},
]


def test_correctness_probability_is_bounded_and_mastery_sensitive() -> None:
    easy = {"id": "q", "topic": "history", "difficulty": 0.2}
    hard = {"id": "q", "topic": "history", "difficulty": 0.8}
    assert 0.05 <= simulator.correctness_probability(TEAMS[0], easy) <= 0.95
    assert simulator.correctness_probability(TEAMS[0], easy) > simulator.correctness_probability(TEAMS[0], hard)
    assert simulator.correctness_probability(TEAMS[0], easy) > simulator.correctness_probability(TEAMS[1], easy)


def test_simulation_is_deterministic_and_reports_competitive_metrics() -> None:
    first = simulator.simulate_tournament(TEAMS, QUESTIONS, simulations=300, seed=7)
    second = simulator.simulate_tournament(TEAMS, QUESTIONS, simulations=300, seed=7)
    assert first == second
    assert first["favorite_team"] in {"Red", "Blue"}
    assert len(first["teams"]) == 2
    assert abs(sum(item["win_probability"] for item in first["teams"]) - 1.0) < 0.01
    assert 0 <= first["tie_rate"] <= 1
    assert 0 <= first["competitive_balance"] <= 1
    assert all("expected_rank" in item and "score_std" in item for item in first["teams"])


def test_simulation_validates_inputs() -> None:
    with pytest.raises(ValueError, match="At least two teams"):
        simulator.simulate_tournament(TEAMS[:1], QUESTIONS, simulations=100)
    with pytest.raises(ValueError, match="between 100"):
        simulator.simulate_tournament(TEAMS, QUESTIONS, simulations=99)
    with pytest.raises(ValueError, match="difficulty"):
        simulator.simulate_tournament(TEAMS, [{"id": "bad", "topic": "history", "difficulty": 2}], simulations=100)


def test_simulator_cli_writes_json(tmp_path: Path) -> None:
    teams_path = tmp_path / "teams.json"
    questions_path = tmp_path / "questions.json"
    output = tmp_path / "reports" / "simulation.json"
    teams_path.write_text(json.dumps(TEAMS), encoding="utf-8")
    questions_path.write_text(json.dumps(QUESTIONS), encoding="utf-8")

    import sys
    old_argv = sys.argv
    sys.argv = [
        "ai_quiz_tournament_simulator.py",
        "--teams", str(teams_path),
        "--questions", str(questions_path),
        "--simulations", "100",
        "--seed", "3",
        "--output", str(output),
    ]
    try:
        simulator.main()
    finally:
        sys.argv = old_argv

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["simulations"] == 100
    assert payload["questions"] == 3
