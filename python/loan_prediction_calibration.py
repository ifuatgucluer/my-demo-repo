#!/usr/bin/env python3
"""Measure probability calibration for binary loan predictions.

The report includes Brier score, log loss, expected calibration error (ECE),
and fixed-width reliability bins. Lower Brier, log loss, and ECE are better.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss, log_loss


def read_table(path: Path) -> pd.DataFrame:
    """Read a CSV or JSON record/list into a DataFrame."""
    if path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        return pd.DataFrame(payload if isinstance(payload, list) else [payload])
    return pd.read_csv(path)


def normalize_labels(series: pd.Series) -> pd.Series:
    """Normalize common binary loan labels to integer outcomes."""
    mapped = series.astype(str).str.strip().str.upper().map(
        {"Y": 1, "N": 0, "1": 1, "0": 0, "YES": 1, "NO": 0}
    )
    if mapped.isna().any():
        unknown = sorted(series[mapped.isna()].astype(str).unique().tolist())
        raise ValueError(f"Unsupported labels found: {unknown}")
    return mapped.astype(int)


def reliability_bins(
    y_true: pd.Series,
    probability: pd.Series,
    *,
    n_bins: int = 10,
) -> list[dict[str, object]]:
    """Return fixed-width probability bins, including empty bins."""
    if n_bins < 2:
        raise ValueError("n_bins must be at least 2")
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    bucket = pd.cut(
        probability,
        bins=edges,
        labels=False,
        include_lowest=True,
        right=True,
    )
    rows: list[dict[str, object]] = []
    for index in range(n_bins):
        mask = bucket == index
        count = int(mask.sum())
        mean_predicted = float(probability[mask].mean()) if count else None
        observed_rate = float(y_true[mask].mean()) if count else None
        rows.append(
            {
                "bin": index,
                "lower_bound": float(edges[index]),
                "upper_bound": float(edges[index + 1]),
                "rows": count,
                "mean_predicted_probability": mean_predicted,
                "observed_positive_rate": observed_rate,
                "absolute_calibration_gap": (
                    abs(mean_predicted - observed_rate)
                    if count
                    else None
                ),
            }
        )
    return rows


def calibration_report(
    y_true: pd.Series,
    probability: pd.Series,
    *,
    n_bins: int = 10,
) -> dict[str, object]:
    """Calculate global calibration metrics and reliability bins."""
    if len(y_true) != len(probability):
        raise ValueError("Truth and probability series must have the same number of rows.")
    if len(y_true) == 0:
        raise ValueError("Calibration requires at least one row.")
    probability = pd.to_numeric(probability, errors="coerce")
    if probability.isna().any():
        raise ValueError("Probability values must be numeric and non-missing.")
    if ((probability < 0) | (probability > 1)).any():
        raise ValueError("Probability values must be between 0 and 1.")

    bins = reliability_bins(y_true.reset_index(drop=True), probability.reset_index(drop=True), n_bins=n_bins)
    weighted_gap = sum(
        (row["rows"] / len(y_true)) * row["absolute_calibration_gap"]
        for row in bins
        if row["rows"]
    )
    return {
        "rows_evaluated": int(len(y_true)),
        "brier_score": float(brier_score_loss(y_true, probability)),
        "log_loss": float(log_loss(y_true, probability, labels=[0, 1])),
        "expected_calibration_error": float(weighted_gap),
        "bins": bins,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--truth", required=True, help="Labeled CSV or JSON file")
    parser.add_argument("--predictions", required=True, help="Predictions CSV or JSON file")
    parser.add_argument("--truth-column", default="Loan_Status")
    parser.add_argument("--probability-column", default="approval_probability")
    parser.add_argument("--bins", type=int, default=10)
    parser.add_argument("--output", default="reports/calibration_report.json")
    args = parser.parse_args()

    truth = read_table(Path(args.truth))
    predictions = read_table(Path(args.predictions))
    if args.truth_column not in truth.columns:
        raise ValueError(f"Truth column not found: {args.truth_column}")
    if args.probability_column not in predictions.columns:
        raise ValueError(f"Probability column not found: {args.probability_column}")
    report = calibration_report(
        normalize_labels(truth[args.truth_column]),
        predictions[args.probability_column],
        n_bins=args.bins,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"Saved calibration report to: {output.resolve()}")


if __name__ == "__main__":
    main()
