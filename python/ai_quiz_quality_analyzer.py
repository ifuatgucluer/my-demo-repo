#!/usr/bin/env python3
"""Audit quiz banks with explainable AI-assisted quality diagnostics.

The analyzer uses TF-IDF cosine similarity to flag exact and near-duplicate
prompts, then reports topic balance, difficulty distribution, and metadata
issues. It does not judge factual correctness; subject-matter review remains
necessary.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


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


def _metadata_issues(question: dict[str, Any]) -> list[str]:
    issues: list[str] = []
    for field in ("id", "topic", "prompt", "difficulty"):
        if field not in question or question[field] is None or str(question[field]).strip() == "":
            issues.append(f"missing_{field}")
    if "prompt" in question and len(str(question["prompt"]).strip()) < 12:
        issues.append("short_prompt")
    if "difficulty" in question:
        try:
            difficulty = float(question["difficulty"])
            if not 0 <= difficulty <= 1:
                issues.append("difficulty_out_of_range")
        except (TypeError, ValueError):
            issues.append("invalid_difficulty")
    if "options" in question and question["options"] is not None:
        options = question["options"]
        if isinstance(options, str):
            options = [item.strip() for item in options.split("|") if item.strip()]
        if len(options) < 2:
            issues.append("too_few_options")
    return issues


def find_similar_questions(
    questions: list[dict[str, Any]],
    *,
    threshold: float = 0.8,
) -> list[dict[str, Any]]:
    """Find unique prompt pairs at or above TF-IDF cosine similarity threshold."""
    if not 0 <= threshold <= 1:
        raise ValueError("similarity threshold must be between 0 and 1")
    prompts = [str(question.get("prompt", "")) for question in questions]
    if len(prompts) < 2:
        return []
    matrix = TfidfVectorizer(lowercase=True, strip_accents="unicode").fit_transform(prompts)
    similarities = cosine_similarity(matrix)
    pairs: list[dict[str, Any]] = []
    for left in range(len(questions)):
        for right in range(left + 1, len(questions)):
            score = float(similarities[left, right])
            if score >= threshold:
                pairs.append(
                    {
                        "left_id": str(questions[left].get("id", left)),
                        "right_id": str(questions[right].get("id", right)),
                        "similarity": round(score, 6),
                    }
                )
    return sorted(pairs, key=lambda pair: pair["similarity"], reverse=True)


def quality_report(
    questions: list[dict[str, Any]],
    *,
    similarity_threshold: float = 0.8,
) -> dict[str, Any]:
    """Create a quality report for a question bank."""
    issues = []
    ids = [str(question.get("id", "")) for question in questions]
    duplicate_ids = {item for item, count in Counter(ids).items() if item and count > 1}
    for index, question in enumerate(questions):
        question_issues = _metadata_issues(question)
        question_id = str(question.get("id", index))
        if question_id in duplicate_ids:
            question_issues.append("duplicate_id")
        if question_issues:
            issues.append({"id": question_id, "issues": sorted(set(question_issues))})

    topic_counts = Counter(str(question.get("topic", "<missing>")) for question in questions)
    difficulties = []
    for question in questions:
        try:
            value = float(question["difficulty"])
            if 0 <= value <= 1:
                difficulties.append(value)
        except (KeyError, TypeError, ValueError):
            continue
    similar_pairs = find_similar_questions(questions, threshold=similarity_threshold)
    return {
        "questions": len(questions),
        "topics": dict(sorted(topic_counts.items())),
        "topic_count": len(topic_counts),
        "difficulty": {
            "valid_values": len(difficulties),
            "mean": round(float(np.mean(difficulties)), 6) if difficulties else None,
            "min": round(float(min(difficulties)), 6) if difficulties else None,
            "max": round(float(max(difficulties)), 6) if difficulties else None,
        },
        "metadata_issues": issues,
        "similarity_threshold": similarity_threshold,
        "similar_question_pairs": similar_pairs,
        "quality_flags": {
            "has_metadata_issues": bool(issues),
            "has_near_duplicates": bool(similar_pairs),
            "has_single_topic": len(topic_counts) <= 1,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", required=True, help="Question bank JSON or CSV")
    parser.add_argument("--threshold", type=float, default=0.8)
    parser.add_argument("--output", default="reports/quiz_quality_report.json")
    args = parser.parse_args()
    report = quality_report(read_records(Path(args.questions)), similarity_threshold=args.threshold)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"Saved quiz quality report to: {output.resolve()}")


if __name__ == "__main__":
    main()
