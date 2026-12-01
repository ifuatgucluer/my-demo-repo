from __future__ import annotations

import sys
import types

import numpy as np
import pandas as pd
import pytest

import loan_prediction_counterfactual as counterfactual


class ThresholdModel:
    """Small deterministic model for testing counterfactual search."""

    def predict_proba(self, frame: pd.DataFrame):
        probability = [0.8 if value >= 110 else 0.2 for value in frame["ApplicantIncome"]]
        return [[1 - value, value] for value in probability]


def test_explain_row_finds_minimal_numeric_counterfactual() -> None:
    row = pd.Series({"ApplicantIncome": 100.0, "Education": "Graduate"})
    report = counterfactual.explain_row(
        ThresholdModel(), row, ["ApplicantIncome", "Education"], threshold=0.5, max_changes=1
    )
    assert report["current_status"] == "N"
    assert report["already_meets_target"] is False
    assert report["scenarios"]
    best = report["scenarios"][0]
    assert best["distance"] == 1
    assert best["changes"]["ApplicantIncome"] >= 110
    assert best["probability"] == 0.8


def test_explain_row_returns_empty_scenarios_when_already_approved() -> None:
    row = pd.Series({"ApplicantIncome": 125.0})
    report = counterfactual.explain_row(ThresholdModel(), row, ["ApplicantIncome"])
    assert report["already_meets_target"] is True
    assert report["scenarios"] == []


def test_explain_row_validates_threshold_and_columns() -> None:
    row = pd.Series({"ApplicantIncome": 100.0})
    with pytest.raises(ValueError, match="between 0 and 1"):
        counterfactual.explain_row(ThresholdModel(), row, ["ApplicantIncome"], threshold=1.0)
    with pytest.raises(ValueError, match="missing required columns"):
        counterfactual.explain_row(ThresholdModel(), row, ["LoanAmount"])


def test_explain_row_rejects_more_than_two_changes() -> None:
    row = pd.Series({"ApplicantIncome": 100.0})
    with pytest.raises(ValueError, match="1 or 2"):
        counterfactual.explain_row(ThresholdModel(), row, ["ApplicantIncome"], max_changes=3)


def test_shap_explanation_returns_ranked_feature_contributions(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeExplanation:
        values = np.array([[0.1, -0.2]])
        base_values = np.array([0.3])

    class FakeExplainer:
        def __init__(self, predict, background, algorithm):
            assert algorithm == "permutation"
            assert predict(background).shape == (1,)

        def __call__(self, frame, max_evals):
            assert max_evals >= 5
            return FakeExplanation()

    monkeypatch.setitem(sys.modules, "shap", types.SimpleNamespace(Explainer=FakeExplainer))
    row = pd.Series({"ApplicantIncome": 100.0, "Education": "Graduate"})
    result = counterfactual.shap_explanation(
        ThresholdModel(), row, ["ApplicantIncome", "Education"], max_evals=5
    )
    assert result["method"] == "shap"
    assert result["model_output"] == 0.2
    assert result["feature_contributions"][0]["feature"] == "Education"


def test_explain_row_rejects_unknown_explanation_method() -> None:
    with pytest.raises(ValueError, match="explanation_method"):
        counterfactual.explain_row(
            ThresholdModel(), pd.Series({"ApplicantIncome": 100.0}),
            ["ApplicantIncome"], explanation_method="lime",
        )
