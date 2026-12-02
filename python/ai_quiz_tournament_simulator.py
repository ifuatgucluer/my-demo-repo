#!/usr/bin/env python3
"""Simulate explainable AI-assisted school quiz tournaments.

The simulator estimates team score distributions and win probabilities from
team-by-topic mastery and question difficulty. It is useful for stress-testing
round design and spotting unfairly dominant or overly random contests; it is
not a forecast of real student behavior.
"""
from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path
from typing import Any


def read_json_records(path: Path) -> list[dict[str, Any]]:
    """Read a JSON array or single object."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    records = payload if isinstance(payload, list) else [payload]
    if not all(isinstance(record, dict) for record in records):
        raise ValueError("Input must contain JSON objects.")
    return records


def _validate_inputs(teams: list[dict[str, Any]], questions: list[dict[str, Any]]) -> None:
    if len(teams) < 2:
        raise ValueError("At least two teams are required.")
    if not questions:
        raise ValueError("At least one question is required.")
    team_ids = [str(team.get("team_id", "")) for team in teams]
    if any(not team_id for team_id in team_ids):
        raise ValueError("Each team requires team_id.")
    if len(set(team_ids)) != len(team_ids):
        raise ValueError("Team IDs must be unique.")
    for team in teams:
        if not isinstance(team.get("mastery"), dict) or not team["mastery"]:
            raise ValueError(f"Mastery must be a non-empty object for {team['team_id']}")
        for topic, value in team["mastery"].items():
            score = float(value)
            if not math.isfinite(score) or not 0 <= score <= 1:
                raise ValueError(f"Mastery must be between 0 and 1 for {team['team_id']}/{topic}")
    for question in questions:
        if "id" not in question or "topic" not in question or "difficulty" not in question:
            raise ValueError("Each question requires id, topic, and difficulty.")
        difficulty = float(question["difficulty"])
        if not math.isfinite(difficulty) or not 0 <= difficulty <= 1:
            raise ValueError(f"Question difficulty must be between 0 and 1: {question['id']}")
        points = float(question.get("points", 1))
        if not math.isfinite(points) or points <= 0:
            raise ValueError(f"Question points must be positive: {question['id']}")
    question_ids = [str(question["id"]) for question in questions]
    if len(set(question_ids)) != len(question_ids):
        raise ValueError("Question IDs must be unique.")


def correctness_probability(team: dict[str, Any], question: dict[str, Any]) -> float:
    """Estimate a bounded Bernoulli success probability for one team/question."""
    mastery = float(team["mastery"].get(str(question["topic"]), 0.35))
    difficulty = float(question["difficulty"])
    probability = 0.15 + 0.8 * mastery - 0.35 * difficulty + 0.15 * mastery * (1 - difficulty)
    return min(0.95, max(0.05, probability))


def simulate_tournament(
    teams: list[dict[str, Any]],
    questions: list[dict[str, Any]],
    *,
    simulations: int = 1000,
    seed: int = 42,
) -> dict[str, Any]:
    """Run Monte Carlo tournament simulations and return interpretable metrics."""
    _validate_inputs(teams, questions)
    if simulations < 100 or simulations > 1_000_000:
        raise ValueError("simulations must be between 100 and 1000000")
    rng = random.Random(seed)
    team_ids = [str(team["team_id"]) for team in teams]
    score_totals = {team_id: 0.0 for team_id in team_ids}
    scores_by_team = {team_id: [] for team_id in team_ids}
    rank_totals = {team_id: 0.0 for team_id in team_ids}
    wins = {team_id: 0 for team_id in team_ids}
    ties = 0
    for _ in range(simulations):
        scores = {team_id: 0.0 for team_id in team_ids}
        for question in questions:
            for team, team_id in zip(teams, team_ids):
                if rng.random() < correctness_probability(team, question):
                    scores[team_id] += float(question.get("points", 1))
        best = max(scores.values())
        winners = [team_id for team_id, score in scores.items() if score == best]
        if len(winners) > 1:
            ties += 1
            for winner in winners:
                wins[winner] += 1 / len(winners)
        else:
            wins[winners[0]] += 1
        ranking = sorted(team_ids, key=lambda team_id: (-scores[team_id], team_id))
        for rank, team_id in enumerate(ranking, start=1):
            rank_totals[team_id] += rank
        for team_id, score in scores.items():
            score_totals[team_id] += score
            scores_by_team[team_id].append(score)
    favorite = max(team_ids, key=lambda team_id: wins[team_id])
    summary = []
    for team_id in team_ids:
        values = scores_by_team[team_id]
        win_probability = wins[team_id] / simulations
        summary.append(
            {
                "team_id": team_id,
                "win_probability": round(win_probability, 6),
                "average_score": round(score_totals[team_id] / simulations, 6),
                "score_std": round(float(math.sqrt(sum((value - score_totals[team_id] / simulations) ** 2 for value in values) / simulations)), 6),
                "expected_rank": round(rank_totals[team_id] / simulations, 6),
            }
        )
    summary.sort(key=lambda item: (-item["win_probability"], item["team_id"]))
    probabilities = [item["win_probability"] for item in summary]
    return {
        "simulations": simulations,
        "seed": seed,
        "questions": len(questions),
        "teams": summary,
        "favorite_team": favorite,
        "tie_rate": round(ties / simulations, 6),
        "competitive_balance": round(1 - max(probabilities) + min(probabilities), 6),
        "policy": "Bernoulli Monte Carlo using mastery, difficulty, and question points",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--teams", required=True, help="Teams JSON file")
    parser.add_argument("--questions", required=True, help="Questions JSON file")
    parser.add_argument("--simulations", type=int, default=5000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", default="reports/quiz_tournament_simulation.json")
    args = parser.parse_args()
    report = simulate_tournament(
        read_json_records(Path(args.teams)),
        read_json_records(Path(args.questions)),
        simulations=args.simulations,
        seed=args.seed,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"Saved tournament simulation to: {output.resolve()}")


if __name__ == "__main__":
    main()
