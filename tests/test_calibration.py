from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

import loan_prediction_calibration as calibration


def test_calibration_report_returns_metrics_and_fixed_width_bins() -> None:
    y_true = pd.Series([0, 0, 1, 1])
    probability = pd.Series([0.1, 0.2, 0.8, 0.9])
    report = calibration.calibration_report(y_true, probability, n_bins=4)
    assert report["rows_evaluated"] == 4
    assert report["brier_score"] < 0.05
    assert report["log_loss"] > 0
    assert report["expected_calibration_error"] <= 0.2
    assert len(report["bins"]) == 4
    assert sum(row["rows"] for row in report["bins"]) == 4


def test_calibration_rejects_invalid_probability_values() -> None:
    with pytest.raises(ValueError, match="between 0 and 1"):
        calibration.calibration_report(pd.Series([0, 1]), pd.Series([-0.1, 1.1]))
    with pytest.raises(ValueError, match="numeric and non-missing"):
        calibration.calibration_report(pd.Series([0, 1]), pd.Series([0.2, "bad"]))


def test_calibration_cli_writes_report(tmp_path: Path) -> None:
    truth = tmp_path / "truth.csv"
    predictions = tmp_path / "predictions.csv"
    output = tmp_path / "reports" / "calibration.json"
    pd.DataFrame({"Loan_Status": ["N", "Y", "Y"]}).to_csv(truth, index=False)
    pd.DataFrame({"approval_probability": [0.1, 0.7, 0.9]}).to_csv(predictions, index=False)

    import sys

    old_argv = sys.argv
    sys.argv = [
        "loan_prediction_calibration.py",
        "--truth", str(truth),
        "--predictions", str(predictions),
        "--bins", "3",
        "--output", str(output),
    ]
    try:
        calibration.main()
    finally:
        sys.argv = old_argv

    payload = json.loads(output.read_text())
    assert payload["rows_evaluated"] == 3
    assert len(payload["bins"]) == 3
