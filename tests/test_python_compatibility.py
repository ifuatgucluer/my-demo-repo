from __future__ import annotations

import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression

import loan_prediction_error_analysis as error_analysis
import loan_prediction_inference as inference
import loan_prediction_model_comparison as comparison


def sample_features() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ApplicantIncome": [5000, 3000, 4200, 2800],
            "Education": ["Graduate", "Not Graduate", "Graduate", "Graduate"],
            "Property_Area": ["Urban", "Rural", "Semiurban", "Urban"],
            "Credit_History": [1.0, 0.0, 1.0, 1.0],
        }
    )


def test_object_string_columns_are_categorical_in_model_comparison() -> None:
    X = sample_features()
    preprocessor = comparison.make_preprocessor(X)
    categorical_columns = list(preprocessor.transformers[1][2])
    assert categorical_columns == ["Education", "Property_Area"]


def test_object_string_columns_are_categorical_in_inference_pipeline() -> None:
    X = sample_features()
    pipeline = inference.build_pipeline(X)
    transformer = pipeline.named_steps["preprocess"]
    categorical_columns = list(transformer.transformers[1][2])
    assert categorical_columns == ["Education", "Property_Area"]
    pipeline.fit(X, pd.Series([1, 0, 1, 0]))


def test_object_string_columns_are_categorical_in_error_analysis_pipeline() -> None:
    X = sample_features()
    pipeline = error_analysis.make_pipeline(X)
    transformer = pipeline.named_steps["preprocess"]
    categorical_columns = list(transformer.transformers[1][2])
    assert categorical_columns == ["Education", "Property_Area"]
    pipeline.fit(X, pd.Series([1, 0, 1, 0]))


def test_model_comparison_pipelines_fit_csv_like_object_data() -> None:
    X = sample_features()
    y = pd.Series([1, 0, 1, 0])
    for model in comparison.build_models(X).values():
        model.fit(X, y)
        assert len(model.predict(X)) == len(X)


def test_logistic_regression_remains_the_inference_classifier() -> None:
    X = sample_features()
    pipeline = inference.build_pipeline(X)
    classifier = pipeline.named_steps["classifier"]
    assert isinstance(classifier, LogisticRegression)


def test_inference_encoder_keeps_sparse_float32_output() -> None:
    X = sample_features()
    pipeline = inference.build_pipeline(X)
    encoder = pipeline.named_steps["preprocess"].transformers[1][1].named_steps["encode"]
    assert encoder.sparse_output is True
    assert encoder.dtype == np.float32
