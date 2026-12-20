from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import pytest

import loan_prediction_inference as inference


@dataclass(frozen=True)
class BenchmarkProfile:
    name: str
    rows: int
    categories: int


PROFILES = [
    BenchmarkProfile("small", rows=1_000, categories=20),
    BenchmarkProfile("medium", rows=10_000, categories=100),
    BenchmarkProfile("high_cardinality", rows=10_000, categories=1_000),
]


def make_profile(profile: BenchmarkProfile) -> tuple[pd.DataFrame, pd.Series]:
    rng = np.random.default_rng(42 + profile.rows + profile.categories)
    frame = pd.DataFrame(
        {
            "ApplicantIncome": rng.integers(1_000, 20_000, size=profile.rows),
            "Credit_History": rng.choice([0.0, 1.0], size=profile.rows),
            "Education": rng.choice(["Graduate", "Not Graduate"], size=profile.rows),
            "Property_Area": rng.choice(["Urban", "Rural", "Semiurban"], size=profile.rows),
            "MerchantSegment": [f"segment-{i}" for i in rng.integers(0, profile.categories, size=profile.rows)],
        }
    )
    target = pd.Series(rng.integers(0, 2, size=profile.rows), name="Loan_Status")
    return frame, target


@pytest.mark.parametrize("profile", PROFILES, ids=lambda profile: profile.name)
def test_pipeline_construction_benchmark(benchmark, profile: BenchmarkProfile) -> None:
    frame, _ = make_profile(profile)
    benchmark(inference.build_pipeline, frame)


@pytest.mark.parametrize("profile", PROFILES, ids=lambda profile: profile.name)
def test_pipeline_fit_benchmark(benchmark, profile: BenchmarkProfile) -> None:
    frame, target = make_profile(profile)

    def fit_pipeline() -> object:
        return inference.build_pipeline(frame).fit(frame, target)

    benchmark(fit_pipeline)


@pytest.mark.parametrize("profile", PROFILES, ids=lambda profile: profile.name)
def test_pipeline_transform_benchmark(benchmark, profile: BenchmarkProfile) -> None:
    frame, target = make_profile(profile)
    fitted = inference.build_pipeline(frame).fit(frame, target)
    transformer = fitted.named_steps["preprocess"]
    benchmark(transformer.transform, frame)
