"""Tests for the sparse-memory CI gate."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "check_sparse_memory_budget.py"
REPORT = REPO_ROOT / "reports" / "categorical-benchmark" / "sparse-memory-comparison.json"


def run_gate(report: Path, minimum_ratio: float = 100.0) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--report",
            str(report),
            "--minimum-reduction-ratio",
            str(minimum_ratio),
        ],
        capture_output=True,
        text=True,
        check=False,
    )


def write_report(path: Path, **overrides: object) -> Path:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    report.update(overrides)
    path.write_text(json.dumps(report), encoding="utf-8")
    return path


def test_committed_report_passes_the_gate() -> None:
    result = run_gate(REPORT)

    assert result.returncode == 0, result.stderr
    assert "PASSED" in result.stdout
    assert "666.64x" in result.stdout


def test_gate_rejects_a_ratio_below_budget(tmp_path: Path) -> None:
    report = write_report(
        tmp_path / "low-ratio.json", dense_float64_to_sparse_reduction_ratio=1.2
    )

    result = run_gate(report)

    assert result.returncode == 1
    assert "below the 100.00x budget" in result.stderr


def test_gate_rejects_missing_fields(tmp_path: Path) -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    del report["dense_float64_bytes"]
    path = tmp_path / "missing-field.json"
    path.write_text(json.dumps(report), encoding="utf-8")

    result = run_gate(path)

    assert result.returncode == 2
    assert "missing fields: dense_float64_bytes" in result.stderr


@pytest.mark.parametrize("density", [0, -0.1, 1.5])
def test_gate_rejects_invalid_density(tmp_path: Path, density: float) -> None:
    report = write_report(tmp_path / f"density-{density}.json", density=density)

    result = run_gate(report)

    assert result.returncode == 2
    assert "density must be within (0, 1]" in result.stderr


def test_gate_rejects_ratio_inconsistent_with_byte_counts(tmp_path: Path) -> None:
    report = write_report(
        tmp_path / "inconsistent.json", sparse_vs_dense_float64_ratio=0.5
    )

    result = run_gate(report)

    assert result.returncode == 1
    assert "does not match the byte counts" in result.stderr


def test_gate_rejects_unreadable_json(tmp_path: Path) -> None:
    path = tmp_path / "broken.json"
    path.write_text("{not json", encoding="utf-8")

    result = run_gate(path)

    assert result.returncode == 2
    assert "invalid report" in result.stderr


def test_gate_rejects_non_finite_reduction_ratio(tmp_path: Path) -> None:
    report = write_report(
        tmp_path / "nan-ratio.json", dense_float64_to_sparse_reduction_ratio=float("nan")
    )

    result = run_gate(report)

    assert result.returncode == 2
    assert "dense_float64_to_sparse_reduction_ratio must be finite" in result.stderr


def test_gate_rejects_inconsistent_sparse_components(tmp_path: Path) -> None:
    report = write_report(tmp_path / "bad-components.json", sparse_data_bytes=40_001)

    result = run_gate(report)

    assert result.returncode == 2
    assert "sparse component bytes do not equal sparse_float32_bytes" in result.stderr
