#!/usr/bin/env python3
"""Create an explainable spaced-repetition schedule from quiz history.

The scheduler converts topic accuracy, recent errors, difficulty, and sample
size into review intervals. It emits both topic cards and a day-by-day plan so
students can turn an AI diagnostic into a practical study routine.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import date, timedelta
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


def _correct(value: Any) -> bool:
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"true", "yes", "y", "1", "correct"}:
            return True
        if normalized in {"false", "no", "n", "0", "incorrect"}:
            return False
    if isinstance(value, (bool, int, float)):
        return bool(value)
    raise ValueError("correct values must be boolean-like")


def _difficulty(value: Any) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError("difficulty values must be numeric") from error
    if not 0 <= result <= 1:
        raise ValueError("difficulty values must be between 0 and 1")
    return result


def _interval_days(accuracy: float, average_difficulty: float, last_correct: bool) -> int:
    """Choose a conservative review interval with errors resetting the clock."""
    if not last_correct or accuracy < 0.5:
        return 1
    if accuracy < 0.75:
        return 2
    if average_difficulty >= 0.7:
        return 3
    if average_difficulty >= 0.45:
        return 5
    return 7


def build_schedule(
    history: list[dict[str, Any]],
    *,
    start_date: str | date | None = None,
    horizon_days: int = 14,
) -> dict[str, Any]:
    """Build topic cards and recurring review dates over a planning horizon."""
    if horizon_days < 1 or horizon_days > 365:
        raise ValueError("horizon_days must be between 1 and 365")
    if start_date is None:
        anchor = date.today()
    elif isinstance(start_date, date):
        anchor = start_date
    else:
        try:
            anchor = date.fromisoformat(str(start_date))
        except ValueError as error:
            raise ValueError("start_date must use YYYY-MM-DD format") from error

    grouped: dict[str, list[dict[str, Any]]] = {}
    for record in history:
        if "topic" not in record or "correct" not in record or "difficulty" not in record:
            raise ValueError("Each history record requires topic, correct, and difficulty.")
        topic = str(record["topic"]).strip()
        if not topic:
            raise ValueError("topic values cannot be empty")
        grouped.setdefault(topic, []).append(
            {"correct": _correct(record["correct"]), "difficulty": _difficulty(record["difficulty"])}
        )

    cards: dict[str, dict[str, Any]] = {}
    calendar: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for topic, attempts in sorted(grouped.items()):
        accuracy = sum(item["correct"] for item in attempts) / len(attempts)
        average_difficulty = sum(item["difficulty"] for item in attempts) / len(attempts)
        last_correct = attempts[-1]["correct"]
        interval = _interval_days(accuracy, average_difficulty, last_correct)
        dates: list[str] = []
        offset = interval
        while offset <= horizon_days:
            review_date = anchor + timedelta(days=offset)
            dates.append(review_date.isoformat())
            calendar[review_date.isoformat()].append(
                {"topic": topic, "session_type": "retrieval_review", "interval_days": offset}
            )
            offset += min(interval * 2, 7)
        if not dates:
            review_date = anchor + timedelta(days=min(interval, horizon_days))
            dates.append(review_date.isoformat())
            calendar[review_date.isoformat()].append(
                {"topic": topic, "session_type": "retrieval_review", "interval_days": interval}
            )
        cards[topic] = {
            "attempts": len(attempts),
            "accuracy": round(accuracy, 6),
            "average_difficulty": round(average_difficulty, 6),
            "last_answer_correct": last_correct,
            "initial_interval_days": interval,
            "review_dates": dates,
            "reason": (
                "error reset" if not last_correct else
                "moderate mastery" if accuracy < 0.75 else
                "stable mastery with difficulty adjustment"
            ),
        }
    return {
        "start_date": anchor.isoformat(),
        "horizon_days": horizon_days,
        "topics": cards,
        "calendar": [
            {"date": key, "reviews": calendar[key]}
            for key in sorted(calendar)
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", required=True, help="Answer history JSON or CSV")
    parser.add_argument("--start-date", help="Planning anchor in YYYY-MM-DD format")
    parser.add_argument("--horizon-days", type=int, default=14)
    parser.add_argument("--output", default="reports/spaced_repetition_schedule.json")
    args = parser.parse_args()
    report = build_schedule(
        read_records(Path(args.history)),
        start_date=args.start_date,
        horizon_days=args.horizon_days,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"Saved spaced-repetition schedule to: {output.resolve()}")


if __name__ == "__main__":
    main()
