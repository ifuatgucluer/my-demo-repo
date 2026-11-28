from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

import loan_prediction_fairness_report as fairness


def test_subgroup_report_contains_overall_and_group_gaps(loan_train: pd.DataFrame) -> None:
    predictions = loan_train[["Loan_Status"]].copy()
    predictions.loc[1, "Loan_Status"] = "Y"
    report = fairness.subgroup_report(
        loan_train,
        predictions,
        group_columns=["Gender", "Education"],
    )
    assert report["overall"]["rows"] == len(loan_train)
    assert set(report["group_columns"]) == {"Gender", "Education"}
    assert len(report["groups"]) >= 4
    assert all("accuracy_gap_vs_overall" in row for row in report["groups"])
    assert all("statistical_parity_difference" in row for row in report["groups"])
    assert all("disparate_impact" in row for row in report["groups"])


def test_subgroup_report_uses_explicit_reference_for_spd_and_di(loan_train: pd.DataFrame) -> None:
    predictions = loan_train[["Loan_Status"]].copy()
    predictions.loc[loan_train["Gender"] == "Female", "Loan_Status"] = "N"
    report = fairness.subgroup_report(
        loan_train,
        predictions,
        group_columns=["Gender"],
        reference_values={"Gender": "Male"},
    )
    female = next(row for row in report["groups"] if row["value"] == "Female")
    male = next(row for row in report["groups"] if row["value"] == "Male")
    assert report["reference_values"] == {"Gender": "Male"}
    assert female["statistical_parity_difference"] == -0.75
    assert female["disparate_impact"] == 0.0
    assert male["statistical_parity_difference"] == 0.0
    assert male["disparate_impact"] == 1.0


def test_subgroup_report_labels_missing_group_values(loan_train: pd.DataFrame) -> None:
    predictions = loan_train[["Loan_Status"]].copy()
    report = fairness.subgroup_report(loan_train, predictions, group_columns=["Gender"])
    values = {row["value"] for row in report["groups"]}
    assert "<missing>" in values
    assert report["overall"]["accuracy"] == 1.0


def test_subgroup_report_rejects_missing_columns(loan_train: pd.DataFrame) -> None:
    predictions = loan_train[["Loan_Status"]].copy()
    with pytest.raises(ValueError, match="Column not found"):
        fairness.subgroup_report(loan_train, predictions, group_columns=["NotAColumn"])


def test_fairness_cli_writes_json_report(tmp_path: Path, loan_train: pd.DataFrame) -> None:
    truth_path = tmp_path / "truth.csv"
    prediction_path = tmp_path / "predictions.csv"
    output = tmp_path / "reports" / "fairness.json"
    loan_train.to_csv(truth_path, index=False)
    loan_train[["Loan_Status"]].to_csv(prediction_path, index=False)

    import sys

    old_argv = sys.argv
    sys.argv = [
        "loan_prediction_fairness_report.py",
        "--truth", str(truth_path),
        "--predictions", str(prediction_path),
        "--group-columns", "Gender",
        "--output", str(output),
    ]
    try:
        fairness.main()
    finally:
        sys.argv = old_argv

    payload = json.loads(output.read_text())
    assert payload["group_columns"] == ["Gender"]
    assert payload["overall"]["predicted_positive_rate"] == 0.625
