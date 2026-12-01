#!/usr/bin/env python3
"""Generate model-agnostic counterfactual explanations for loan predictions.

For each applicant, the tool searches small, bounded changes to one or two
features and reports scenarios that cross a requested approval-probability
threshold. It explains model behavior; it does not establish that a real-world
applicant should change a protected attribute or guarantee loan approval.
"""
from __future__ import annotations

import argparse
import itertools
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd


def load_records(path: Path) -> pd.DataFrame:
    """Read one or more applicant records from JSON or CSV."""
    if path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        return pd.DataFrame(payload if isinstance(payload, list) else [payload])
    return pd.read_csv(path)


def _categorical_values(model: Any, feature: str, current: Any) -> list[Any]:
    """Extract known one-hot categories from a saved inference pipeline."""
    try:
        transformer = model.named_steps["preprocess"]
        categorical = transformer.named_transformers_["categorical"]
        encoder = categorical.named_steps["encode"]
        columns = transformer.transformers_[1][2]
        if feature in columns:
            values = encoder.categories_[columns.index(feature)].tolist()
            return [value for value in values if pd.notna(value) and value != current]
    except (AttributeError, KeyError, IndexError, ValueError):
        pass
    return []


def candidate_values(model: Any, row: pd.Series, feature: str) -> list[Any]:
    """Create safe local alternatives for one feature."""
    current = row[feature]
    if pd.isna(current):
        return _categorical_values(model, feature, current)
    if isinstance(current, (int, float, np.integer, np.floating)) and not isinstance(current, bool):
        value = float(current)
        scale = max(abs(value), 1.0)
        alternatives = [max(0.0, value - 0.25 * scale), max(0.0, value - 0.10 * scale), value + 0.10 * scale, value + 0.25 * scale]
        return list(dict.fromkeys(round(item, 6) for item in alternatives if item != value))
    return _categorical_values(model, feature, current)


def _probability(model: Any, row: pd.Series, features: list[str]) -> float:
    """Score one candidate row with the saved binary classifier."""
    frame = pd.DataFrame([row[features].to_dict()])
    probabilities = np.asarray(model.predict_proba(frame))
    return float(probabilities[0, 1])


def shap_explanation(
    model: Any,
    row: pd.Series,
    features: list[str],
    *,
    max_evals: int = 100,
) -> dict[str, object]:
    """Return local SHAP attributions for the positive-class probability.

    SHAP is intentionally optional because the base counterfactual workflow does
    not require it. Install ``requirements-explainability.txt`` to enable this
    method.
    """
    try:
        import shap
    except ImportError as error:
        raise RuntimeError(
            "SHAP is not installed. Install requirements-explainability.txt "
            "or use --explanation-method none."
        ) from error

    frame = pd.DataFrame([row[features].to_dict()])

    def predict(values: Any) -> np.ndarray:
        candidate_frame = pd.DataFrame(values, columns=features)
        return np.asarray(model.predict_proba(candidate_frame))[:, 1]

    explainer = shap.Explainer(predict, frame, algorithm="permutation")
    explanation = explainer(frame, max_evals=max(max_evals, 2 * len(features) + 1))
    values = np.asarray(explanation.values)
    if values.ndim == 3:
        values = values[:, :, 1]
    values = values[0]
    base_value = float(np.asarray(explanation.base_values).reshape(-1)[0])
    model_output = float(values.sum() + base_value)
    contributions = [
        {"feature": feature, "shap_value": round(float(value), 6)}
        for feature, value in zip(features, values)
    ]
    contributions.sort(key=lambda item: abs(item["shap_value"]), reverse=True)
    return {
        "method": "shap",
        "base_value": round(base_value, 6),
        "model_output": round(model_output, 6),
        "feature_contributions": contributions,
    }


def explain_row(
    model: Any,
    row: pd.Series,
    features: list[str],
    *,
    threshold: float = 0.5,
    max_changes: int = 2,
    max_scenarios: int = 5,
    explanation_method: str = "none",
) -> dict[str, object]:
    """Search bounded one/two-feature counterfactuals for one applicant."""
    if not 0 < threshold < 1:
        raise ValueError("threshold must be between 0 and 1")
    if max_changes < 1 or max_changes > 2:
        raise ValueError("max_changes must be 1 or 2")
    if explanation_method not in {"none", "shap"}:
        raise ValueError("explanation_method must be 'none' or 'shap'")
    missing = [feature for feature in features if feature not in row.index]
    if missing:
        raise ValueError(f"Input is missing required columns: {missing}")

    base = row.copy()
    base_probability = _probability(model, base, features)
    base_status = "Y" if base_probability >= threshold else "N"
    explanation = (
        shap_explanation(model, base, features)
        if explanation_method == "shap"
        else None
    )
    if base_status == "Y":
        result = {
            "current_probability": round(base_probability, 6),
            "current_status": base_status,
            "target_probability": threshold,
            "already_meets_target": True,
            "scenarios": [],
        }
        if explanation is not None:
            result["explanation"] = explanation
        return result

    alternatives = {
        feature: candidate_values(model, base, feature)
        for feature in features
    }
    scenarios: list[dict[str, object]] = []
    for change_count in range(1, max_changes + 1):
        for selected in itertools.combinations(
            [feature for feature in features if alternatives[feature]], change_count
        ):
            for values in itertools.product(*(alternatives[feature] for feature in selected)):
                candidate = base.copy()
                changes: dict[str, Any] = {}
                for feature, value in zip(selected, values):
                    candidate[feature] = value
                    changes[feature] = value
                probability = _probability(model, candidate, features)
                if probability >= threshold:
                    scenarios.append(
                        {
                            "changes": changes,
                            "probability": round(probability, 6),
                            "probability_gain": round(probability - base_probability, 6),
                            "changed_features": list(selected),
                            "distance": change_count,
                        }
                    )
    scenarios.sort(key=lambda item: (item["distance"], -item["probability_gain"]))
    result = {
        "current_probability": round(base_probability, 6),
        "current_status": base_status,
        "target_probability": threshold,
        "already_meets_target": False,
        "scenarios": scenarios[:max_scenarios],
    }
    if explanation is not None:
        result["explanation"] = explanation
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, help="Joblib artifact created by loan_prediction_inference.py")
    parser.add_argument("--input", required=True, help="Applicant JSON or CSV")
    parser.add_argument("--output", default="reports/counterfactual_explanations.json")
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--max-changes", type=int, choices=[1, 2], default=2)
    parser.add_argument("--max-scenarios", type=int, default=5)
    parser.add_argument(
        "--explanation-method",
        choices=["none", "shap"],
        default="none",
        help="Optional local attribution method; SHAP requires requirements-explainability.txt",
    )
    args = parser.parse_args()

    artifact = joblib.load(args.model)
    model, features = artifact["model"], artifact["features"]
    records = load_records(Path(args.input))
    explanations = [
        explain_row(
            model,
            row,
            features,
            threshold=args.threshold,
            max_changes=args.max_changes,
            max_scenarios=args.max_scenarios,
            explanation_method=args.explanation_method,
        )
        for _, row in records.iterrows()
    ]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(explanations, indent=2, default=str), encoding="utf-8")
    print(json.dumps(explanations, indent=2, default=str))
    print(f"Saved counterfactual explanations to: {output.resolve()}")


if __name__ == "__main__":
    main()
