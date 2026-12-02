#!/usr/bin/env python3
"""Generate an explainable AI learning-coach report from quiz history.

The coach detects topic-level weakness, challenge exposure, repeated-error
signals, and response-time friction, then produces a prioritized study plan.
It is a diagnostic aid for students and teachers, not a final assessment.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import pandas as pd


def read_records(path: Path) -> list[dict[str, Any]]:
    """Read JSON records or CSV rows."""
    if path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        records = payload if isinstance(payload, list) else [payload]
    else:
        records = pd.read_csv(path).to_dict(orient="records")
    if not all(isinstance(record, dict) for record in records):
        raise ValueError("Input must contain JSON objects or CSV rows.")
    return records


def _as_bool(value: Any) -> bool:
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "yes", "y", "1", "correct"}:
            return True
        if normalized in {"false", "no", "n", "0", "incorrect"}:
            return False
    if isinstance(value, (bool, int, float)):
        return bool(value)
    raise ValueError("correct values must be boolean-like")


def _as_difficulty(value: Any) -> float:
    try:
        difficulty = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError("difficulty values must be numeric") from error
    if not 0 <= difficulty <= 1:
        raise ValueError("difficulty values must be between 0 and 1")
    return difficulty


def analyze_history(
    history: list[dict[str, Any]],
    *,
    slow_seconds: float = 30.0,
) -> dict[str, Any]:
    """Create topic diagnostics and a prioritized, explainable study plan."""
    if slow_seconds <= 0 or not math.isfinite(slow_seconds):
        raise ValueError("slow_seconds must be a positive finite number")
    if not history:
        return {"attempts": 0, "topics": {}, "study_plan": []}

    grouped: dict[str, list[dict[str, Any]]] = {}
    for record in history:
        if "topic" not in record or "correct" not in record or "difficulty" not in record:
            raise ValueError("Each history record requires topic, correct, and difficulty.")
        topic = str(record["topic"]).strip()
        if not topic:
            raise ValueError("topic values cannot be empty")
        grouped.setdefault(topic, []).append(
            {
                "correct": _as_bool(record["correct"]),
                "difficulty": _as_difficulty(record["difficulty"]),
                "seconds": float(record["seconds"]) if record.get("seconds") is not None else None,
            }
        )

    topics: dict[str, dict[str, Any]] = {}
    for topic, attempts in sorted(grouped.items()):
        accuracy = sum(item["correct"] for item in attempts) / len(attempts)
        average_difficulty = sum(item["difficulty"] for item in attempts) / len(attempts)
        incorrect = [item for item in attempts if not item["correct"]]
        slow_attempts = [item for item in attempts if item["seconds"] is not None and item["seconds"] > slow_seconds]
        high_difficulty_errors = [item for item in incorrect if item["difficulty"] >= 0.6]
        if accuracy < 0.5:
            risk = "high"
            action = "reteach_concepts_and_practice_foundations"
        elif accuracy < 0.75 or high_difficulty_errors:
            risk = "medium"
            action = "targeted_practice_with_hints"
        else:
            risk = "low"
            action = "spaced_recall_and_challenge_questions"
        if slow_attempts and risk != "high":
            action = "timed_practice_and_strategy_review"
        priority = (1 - accuracy) * (0.5 + average_difficulty) + 0.1 * (len(slow_attempts) / len(attempts))
        topics[topic] = {
            "attempts": len(attempts),
            "accuracy": round(accuracy, 6),
            "average_difficulty": round(average_difficulty, 6),
            "incorrect_attempts": len(incorrect),
            "high_difficulty_errors": len(high_difficulty_errors),
            "slow_attempts": len(slow_attempts),
            "risk": risk,
            "recommended_action": action,
            "priority": round(priority, 6),
        }

    plan = [
        {
            "topic": topic,
            "priority": diagnostics["priority"],
            "risk": diagnostics["risk"],
            "recommended_action": diagnostics["recommended_action"],
            "why": (
                f"{diagnostics['incorrect_attempts']} incorrect of {diagnostics['attempts']} attempts; "
                f"average difficulty {diagnostics['average_difficulty']:.2f}"
            ),
        }
        for topic, diagnostics in sorted(topics.items(), key=lambda item: (-item[1]["priority"], item[0]))
    ]
    return {"attempts": len(history), "topics": topics, "study_plan": plan}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", required=True, help="Answer history JSON or CSV")
    parser.add_argument("--slow-seconds", type=float, default=30.0)
    parser.add_argument("--output", default="reports/learning_coach_report.json")
    args = parser.parse_args()
    report = analyze_history(read_records(Path(args.history)), slow_seconds=args.slow_seconds)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"Saved learning coach report to: {output.resolve()}")


if __name__ == "__main__":
    main()
