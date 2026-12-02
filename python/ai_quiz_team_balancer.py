#!/usr/bin/env python3
"""Form explainably balanced teams for school knowledge competitions.

The balancer uses topic mastery profiles to maximize complementary coverage and
keep team averages close. It is a deterministic heuristic, not a judgment of
student ability or a substitute for teacher knowledge of collaboration needs.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def read_students(path: Path) -> list[dict[str, Any]]:
    """Read student profiles from JSON or a long-form CSV."""
    if path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        records = payload if isinstance(payload, list) else [payload]
    else:
        frame = pd.read_csv(path)
        required = {"student_id", "topic", "mastery"}
        if not required.issubset(frame.columns):
            raise ValueError("CSV must contain student_id, topic, and mastery columns.")
        grouped: dict[str, dict[str, Any]] = {}
        for row in frame.to_dict(orient="records"):
            grouped.setdefault(str(row["student_id"]), {"student_id": str(row["student_id"]), "mastery": {}})
            grouped[str(row["student_id"])] ["mastery"][str(row["topic"])] = row["mastery"]
        records = list(grouped.values())
    if not all(isinstance(record, dict) for record in records):
        raise ValueError("Input must contain student profile objects.")
    return records


def _normalize_students(students: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    if not students:
        raise ValueError("At least one student is required.")
    normalized: list[dict[str, Any]] = []
    ids: set[str] = set()
    topics: set[str] = set()
    for student in students:
        if "student_id" not in student or "mastery" not in student:
            raise ValueError("Each student requires student_id and mastery.")
        student_id = str(student["student_id"])
        if student_id in ids:
            raise ValueError(f"Duplicate student_id: {student_id}")
        if not isinstance(student["mastery"], dict) or not student["mastery"]:
            raise ValueError(f"Mastery must be a non-empty object for {student_id}")
        mastery: dict[str, float] = {}
        for topic, value in student["mastery"].items():
            try:
                score = float(value)
            except (TypeError, ValueError) as error:
                raise ValueError(f"Mastery must be numeric for {student_id}/{topic}") from error
            if not 0 <= score <= 1 or not math.isfinite(score):
                raise ValueError(f"Mastery must be between 0 and 1 for {student_id}/{topic}")
            mastery[str(topic)] = score
            topics.add(str(topic))
        ids.add(student_id)
        normalized.append({"student_id": student_id, "mastery": mastery})
    return normalized, sorted(topics)


def _team_metrics(team: list[dict[str, Any]], topics: list[str]) -> dict[str, Any]:
    topic_means = {
        topic: float(np.mean([student["mastery"].get(topic, 0.0) for student in team]))
        for topic in topics
    }
    coverage = [topic for topic, values in topic_means.items() if values >= 0.6]
    individual_overall = [float(np.mean(list(student["mastery"].values()))) for student in team]
    return {
        "size": len(team),
        "average_mastery": round(float(np.mean(individual_overall)), 6) if team else 0.0,
        "topic_means": {topic: round(value, 6) for topic, value in topic_means.items()},
        "strong_topics": coverage,
        "coverage_count": len(coverage),
    }


def build_teams(
    students: list[dict[str, Any]],
    *,
    n_teams: int,
    team_size: int,
) -> dict[str, Any]:
    """Build deterministic teams emphasizing complementary topic coverage."""
    if n_teams < 1 or team_size < 1:
        raise ValueError("n_teams and team_size must be positive")
    normalized, topics = _normalize_students(students)
    required = n_teams * team_size
    if len(normalized) < required:
        raise ValueError(f"At least {required} students are required.")
    overall_target = float(np.mean([np.mean(list(student["mastery"].values())) for student in normalized]))
    ranked = sorted(normalized, key=lambda student: (-np.mean(list(student["mastery"].values())), student["student_id"]))
    teams: list[list[dict[str, Any]]] = [[] for _ in range(n_teams)]
    seeded: set[str] = set()
    # Seed with distinct strongest topics first so later greedy assignment can
    # build complementary teams instead of clustering the same specialty.
    topic_candidates = sorted(
        topics,
        key=lambda topic: max(student["mastery"].get(topic, 0.0) for student in normalized),
        reverse=True,
    )
    for index in range(n_teams):
        candidates = [
            student for student in normalized
            if student["student_id"] not in seeded
        ]
        preferred_topic = topic_candidates[index % len(topic_candidates)]
        candidates.sort(
            key=lambda student: (-student["mastery"].get(preferred_topic, 0.0), student["student_id"])
        )
        student = candidates[0]
        teams[index].append(student)
        seeded.add(student["student_id"])
    for student in ranked:
        if student["student_id"] in seeded:
            continue
        available = [team for team in teams if len(team) < team_size]
        scored: list[tuple[float, int]] = []
        for index, team in enumerate(available):
            before = _team_metrics(team, topics)
            after = _team_metrics(team + [student], topics)
            coverage_gain = after["coverage_count"] - before["coverage_count"]
            balance = 1.0 - abs(after["average_mastery"] - overall_target)
            score = 2.0 * coverage_gain + balance
            scored.append((score, teams.index(team)))
        _, chosen_index = max(scored, key=lambda item: (item[0], -item[1]))
        teams[chosen_index].append(student)

    output_teams = []
    for index, team in enumerate(teams, start=1):
        metrics = _team_metrics(team, topics)
        output_teams.append({
            "team_id": f"team-{index}",
            "members": [student["student_id"] for student in team],
            "metrics": metrics,
        })
    averages = [team["metrics"]["average_mastery"] for team in output_teams]
    return {
        "n_teams": n_teams,
        "team_size": team_size,
        "topics": topics,
        "overall_average_mastery": round(overall_target, 6),
        "team_balance_gap": round(float(max(averages) - min(averages)), 6),
        "teams": output_teams,
        "policy": "seed by overall mastery; assign remaining students by complementary topic coverage and balance",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--students", required=True, help="Student profile JSON or long-form CSV")
    parser.add_argument("--teams", type=int, required=True)
    parser.add_argument("--team-size", type=int, required=True)
    parser.add_argument("--output", default="reports/quiz_team_balance.json")
    args = parser.parse_args()
    report = build_teams(read_students(Path(args.students)), n_teams=args.teams, team_size=args.team_size)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"Saved team balance report to: {output.resolve()}")


if __name__ == "__main__":
    main()
