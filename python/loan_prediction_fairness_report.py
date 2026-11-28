#!/usr/bin/env python3
"""Create subgroup performance and fairness diagnostics for loan predictions.

The report is descriptive rather than a legal fairness determination. It compares
classification quality, positive prediction rates, and error rates across values
of one or more applicant attributes.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score


def read_table(path: Path) -> pd.DataFrame:
    """Read a CSV or JSON record/list into a DataFrame."""
    if path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        return pd.DataFrame(payload if isinstance(payload, list) else [payload])
    return pd.read_csv(path)


def normalize_labels(series: pd.Series) -> pd.Series:
    """Normalize common binary loan labels to integers."""
    mapped = series.astype(str).str.strip().str.upper().map(
        {"Y": 1, "N": 0, "1": 1, "0": 0, "YES": 1, "NO": 0}
    )
    if mapped.isna().any():
        unknown = sorted(series[mapped.isna()].astype(str).unique().tolist())
        raise ValueError(f"Unsupported labels found: {unknown}")
    return mapped.astype(int)


def _metric_row(y_true: pd.Series, y_pred: pd.Series, group: str, value: str) -> dict[str, object]:
    """Build one stable, JSON-serializable subgroup metric row."""
    return {
        "group": group,
        "value": value,
        "rows": int(len(y_true)),
        "actual_positive_rate": float(y_true.mean()) if len(y_true) else 0.0,
        "predicted_positive_rate": float(y_pred.mean()) if len(y_pred) else 0.0,
        "accuracy": float(accuracy_score(y_true, y_pred)) if len(y_true) else 0.0,
        "precision": float(precision_score(y_true, y_pred, zero_division=0)) if len(y_true) else 0.0,
        "recall": float(recall_score(y_true, y_pred, zero_division=0)) if len(y_true) else 0.0,
        "f1": float(f1_score(y_true, y_pred, zero_division=0)) if len(y_true) else 0.0,
        "error_rate": float((y_true != y_pred).mean()) if len(y_true) else 0.0,
    }


def subgroup_report(
    truth: pd.DataFrame,
    predictions: pd.DataFrame,
    *,
    truth_column: str = "Loan_Status",
    prediction_column: str = "Loan_Status",
    group_columns: list[str] | None = None,
) -> dict[str, object]:
    """Calculate overall and per-value diagnostics for requested group columns."""
    groups = group_columns or ["Gender", "Education", "Property_Area"]
    for column in [truth_column, *groups]:
        if column not in truth.columns:
            raise ValueError(f"Column not found in truth data: {column}")
    if prediction_column not in predictions.columns:
        raise ValueError(f"Column not found in predictions: {prediction_column}")
    if len(truth) != len(predictions):
        raise ValueError("Truth and prediction files must contain the same number of rows.")

    y_true = normalize_labels(truth[truth_column])
    y_pred = normalize_labels(predictions[prediction_column])
    overall = _metric_row(y_true, y_pred, "__overall__", "__all__")
    rows: list[dict[str, object]] = []
    for column in groups:
        values = truth[column].astype("string").fillna("<missing>")
        for value in sorted(values.unique().tolist()):
            mask = values == value
            row = _metric_row(y_true[mask], y_pred[mask], column, str(value))
            row["accuracy_gap_vs_overall"] = float(row["accuracy"] - overall["accuracy"])
            row["predicted_positive_rate_gap_vs_overall"] = float(
                row["predicted_positive_rate"] - overall["predicted_positive_rate"]
            )
            rows.append(row)
    return {"overall": overall, "groups": rows, "group_columns": groups}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--truth", required=True, help="Labeled CSV or JSON file")
    parser.add_argument("--predictions", required=True, help="Predictions CSV or JSON file")
    parser.add_argument("--truth-column", default="Loan_Status")
    parser.add_argument("--prediction-column", default="Loan_Status")
    parser.add_argument(
        "--group-columns",
        nargs="+",
        default=["Gender", "Education", "Property_Area"],
        help="Applicant columns to audit; defaults to common loan attributes",
    )
    parser.add_argument("--output", default="reports/fairness_report.json")
    args = parser.parse_args()

    result = subgroup_report(
        read_table(Path(args.truth)),
        read_table(Path(args.predictions)),
        truth_column=args.truth_column,
        prediction_column=args.prediction_column,
        group_columns=args.group_columns,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    print(f"Saved subgroup report to: {output.resolve()}")


if __name__ == "__main__":
    main()
