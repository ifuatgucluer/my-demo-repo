#!/usr/bin/env python3
"""Select personalized quiz questions with explainable active learning.

The engine uses Beta-Bernoulli updates per topic to estimate mastery and
uncertainty. It then prioritizes questions whose difficulty is near the
estimated mastery while favoring topics with more uncertainty. This is a
transparent educational heuristic, not a replacement for teacher judgment.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import pandas as pd


def read_records(path: Path) -> list[dict[str, Any]]:
    """Read a JSON array/object or CSV into record dictionaries."""
    if path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        records = payload if isinstance(payload, list) else [payload]
    else:
        records = pd.read_csv(path).to_dict(orient="records")
    if not all(isinstance(record, dict) for record in records):
        raise ValueError("Input must contain JSON objects or CSV rows.")
    return records


def estimate_mastery(history: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    """Estimate topic mastery with a Beta(1, 1) prior.

    History records require ``topic`` and ``correct``. Optional ``weight`` can
    emphasize a response, but is clipped to a positive finite value.
    """
    counts: dict[str, list[float]] = {}
    for record in history:
        if "topic" not in record or "correct" not in record:
            raise ValueError("Each history record must contain topic and correct.")
        topic = str(record["topic"])
        correct = record["correct"]
        if isinstance(correct, str):
            correct = correct.strip().lower() in {"1", "true", "yes", "y"}
        if not isinstance(correct, (bool, int, float)):
            raise ValueError("History correct values must be boolean-like.")
        weight = float(record.get("weight", 1.0))
        if not math.isfinite(weight) or weight <= 0:
            raise ValueError("History weight must be a positive finite number.")
        alpha, beta = counts.setdefault(topic, [1.0, 1.0])
        counts[topic] = [alpha + weight if bool(correct) else alpha, beta if bool(correct) else beta + weight]

    result: dict[str, dict[str, float]] = {}
    for topic, (alpha, beta) in counts.items():
        total = alpha + beta
        result[topic] = {
            "mastery": alpha / total,
            "uncertainty": 1.0 / math.sqrt(total),
            "observations": total - 2.0,
            "alpha": alpha,
            "beta": beta,
        }
    return result


def _validate_question(question: dict[str, Any]) -> None:
    required = {"id", "topic", "prompt", "difficulty"}
    missing = sorted(required - question.keys())
    if missing:
        raise ValueError(f"Question is missing required fields: {missing}")
    difficulty = float(question["difficulty"])
    if not 0 <= difficulty <= 1:
        raise ValueError("Question difficulty must be between 0 and 1.")


def score_question(
    question: dict[str, Any],
    mastery: dict[str, dict[str, float]],
    *,
    asked_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Return a question with its explainable active-learning score."""
    _validate_question(question)
    asked = asked_ids or set()
    topic = str(question["topic"])
    state = mastery.get(topic, {"mastery": 0.5, "uncertainty": 1.0})
    difficulty = float(question["difficulty"])
    alignment = 1.0 - abs(difficulty - state["mastery"])
    novelty = 0.0 if str(question["id"]) in asked else 1.0
    score = state["uncertainty"] * alignment * novelty
    result = dict(question)
    result["selection_score"] = round(score, 6)
    result["selection_reason"] = {
        "topic_mastery": round(state["mastery"], 6),
        "topic_uncertainty": round(state["uncertainty"], 6),
        "difficulty_alignment": round(alignment, 6),
        "novel_question": bool(novelty),
    }
    return result


def build_session(
    questions: list[dict[str, Any]],
    history: list[dict[str, Any]],
    *,
    n_questions: int = 5,
    already_asked: set[str] | None = None,
) -> dict[str, Any]:
    """Select a diverse adaptive session and return mastery diagnostics."""
    if n_questions < 1:
        raise ValueError("n_questions must be at least 1")
    mastery = estimate_mastery(history)
    asked = set(already_asked or set())
    candidates = [score_question(question, mastery, asked_ids=asked) for question in questions]
    selected: list[dict[str, Any]] = []
    selected_topics: set[str] = set()
    for _ in range(min(n_questions, len(candidates))):
        remaining = [question for question in candidates if str(question["id"]) not in asked]
        if not remaining:
            break
        remaining.sort(
            key=lambda question: (
                question["selection_score"],
                str(question["id"]),
            ),
            reverse=True,
        )
        diverse = [question for question in remaining if question["topic"] not in selected_topics]
        chosen = (diverse or remaining)[0]
        selected.append(chosen)
        selected_topics.add(str(chosen["topic"]))
        asked.add(str(chosen["id"]))
        for question in candidates:
            if str(question["id"]) not in asked:
                question.update(score_question(question, mastery, asked_ids=asked))
    return {
        "questions": selected,
        "mastery": mastery,
        "selection_policy": "uncertainty x difficulty_alignment x novelty, with topic diversity",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", required=True, help="Question bank JSON or CSV")
    parser.add_argument("--history", required=True, help="Answer history JSON or CSV")
    parser.add_argument("--output", default="reports/adaptive_quiz_session.json")
    parser.add_argument("--n-questions", type=int, default=5)
    parser.add_argument("--already-asked", nargs="*", default=[])
    args = parser.parse_args()

    result = build_session(
        read_records(Path(args.questions)),
        read_records(Path(args.history)),
        n_questions=args.n_questions,
        already_asked=set(args.already_asked),
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    print(f"Saved adaptive quiz session to: {output.resolve()}")


if __name__ == "__main__":
    main()
