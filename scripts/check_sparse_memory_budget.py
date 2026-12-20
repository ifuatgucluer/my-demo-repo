#!/usr/bin/env python3
"""Validate the sparse-memory benchmark JSON and enforce a reduction budget.

The gate is deliberately read-only: it reads an existing benchmark report and
exits non-zero when the measured saving drops below the configured threshold.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

REQUIRED_FIELDS = {
    "rows": int,
    "categories": int,
    "nnz": int,
    "density": float,
    "dense_elements": int,
    "sparse_data_bytes": int,
    "sparse_indices_bytes": int,
    "sparse_indptr_bytes": int,
    "sparse_metadata_bytes": int,
    "sparse_float32_bytes": int,
    "dense_float64_bytes": int,
    "dense_float32_theoretical_bytes": int,
    "sparse_data_itemsize": int,
    "sparse_indices_itemsize": int,
    "sparse_indptr_itemsize": int,
    "dense_float64_itemsize": int,
    "dense_float32_itemsize": int,
    "dense_float64_to_sparse_reduction_ratio": float,
}


def load_report(path: Path) -> dict[str, object]:
    report = json.loads(path.read_text(encoding="utf-8"))
    missing = [field for field in REQUIRED_FIELDS if field not in report]
    if missing:
        raise ValueError(f"missing fields: {', '.join(missing)}")
    for field, expected_type in REQUIRED_FIELDS.items():
        value = report[field]
        if expected_type is float and isinstance(value, int) and not isinstance(value, bool):
            report[field] = float(value)
            continue
        if not isinstance(value, expected_type) or isinstance(value, bool):
            raise ValueError(f"{field} must be {expected_type.__name__}")
    if report["nnz"] <= 0 or report["rows"] <= 0 or report["categories"] <= 0:
        raise ValueError("rows, categories and nnz must be positive")
    if not 0 < report["density"] <= 1:
        raise ValueError("density must be within (0, 1]")
    if report["dense_float64_bytes"] <= report["sparse_float32_bytes"]:
        raise ValueError("dense float64 output must exceed the sparse output")
    for field in ("density", "dense_float64_to_sparse_reduction_ratio"):
        if not math.isfinite(float(report[field])):
            raise ValueError(f"{field} must be finite")
    component_total = (
        report["sparse_data_bytes"]
        + report["sparse_indices_bytes"]
        + report["sparse_indptr_bytes"]
    )
    if component_total != report["sparse_float32_bytes"]:
        raise ValueError("sparse component bytes do not equal sparse_float32_bytes")
    if report["sparse_metadata_bytes"] != (
        report["sparse_indices_bytes"] + report["sparse_indptr_bytes"]
    ):
        raise ValueError("sparse_metadata_bytes does not match indices plus indptr")
    if report["dense_elements"] * report["dense_float64_itemsize"] != report["dense_float64_bytes"]:
        raise ValueError("dense float64 byte formula does not match the report")
    if report["dense_elements"] * report["dense_float32_itemsize"] != report["dense_float32_theoretical_bytes"]:
        raise ValueError("dense float32 theoretical byte formula does not match the report")
    return report


def evaluate(report: dict[str, object], minimum_ratio: float) -> list[str]:
    problems: list[str] = []
    ratio = float(report["dense_float64_to_sparse_reduction_ratio"])
    if not math.isfinite(ratio):
        problems.append("reduction ratio must be finite")
    if ratio < minimum_ratio:
        problems.append(
            f"reduction ratio {ratio:.2f}x is below the {minimum_ratio:.2f}x budget"
        )
    measured = report["sparse_float32_bytes"] / report["dense_float64_bytes"]
    declared = float(report["sparse_vs_dense_float64_ratio"]) if "sparse_vs_dense_float64_ratio" in report else measured
    if abs(measured - declared) > 1e-6:
        problems.append("sparse_vs_dense_float64_ratio does not match the byte counts")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--report",
        type=Path,
        default=Path("reports/categorical-benchmark/sparse-memory-comparison.json"),
    )
    parser.add_argument("--minimum-reduction-ratio", type=float, default=100.0)
    args = parser.parse_args()

    try:
        report = load_report(args.report)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"sparse memory gate: invalid report: {error}", file=sys.stderr)
        return 2

    problems = evaluate(report, args.minimum_reduction_ratio)
    summary = (
        f"sparse float32 {report['sparse_float32_bytes']:,} B vs "
        f"dense float64 {report['dense_float64_bytes']:,} B "
        f"({report['dense_float64_to_sparse_reduction_ratio']:.2f}x)"
    )
    if problems:
        print(f"sparse memory gate: FAILED - {summary}", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1

    print(f"sparse memory gate: PASSED - {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
