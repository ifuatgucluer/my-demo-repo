#!/usr/bin/env python3
"""Compare CSR, COO, and CSC overhead and matvec speed for sparse one-hot data."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.preprocessing import OneHotEncoder


def timed_mean_ms(matrix: sparse.spmatrix, vector: np.ndarray, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        result = matrix @ vector
        samples.append((time.perf_counter_ns() - start) / 1_000_000)
        if result.shape[0] != matrix.shape[0]:
            raise RuntimeError("unexpected matvec result shape")
    return float(np.mean(samples))


def measure(rows: int, categories: int, repeats: int) -> dict[str, object]:
    values = np.arange(rows, dtype=np.int64) % categories
    frame = pd.DataFrame({"MerchantSegment": [f"segment-{value}" for value in values]})
    encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=True, dtype=np.float32)
    csr = encoder.fit_transform(frame).tocsr()
    coo = csr.tocoo()
    csc = csr.tocsc()
    vector = np.ones(csr.shape[1], dtype=np.float32)
    matrices = {"csr": csr, "coo": coo, "csc": csc}
    formats: dict[str, dict[str, object]] = {}
    for name, matrix in matrices.items():
        component_bytes = {
            "data": int(matrix.data.nbytes),
            "indices_or_row": int(matrix.indices.nbytes if name != "coo" else matrix.row.nbytes),
            "indptr_or_col": int(matrix.indptr.nbytes if name != "coo" else matrix.col.nbytes),
        }
        formats[name] = {
            "shape": list(matrix.shape),
            "nnz": int(matrix.nnz),
            "density": float(matrix.nnz / (matrix.shape[0] * matrix.shape[1])),
            "component_bytes": component_bytes,
            "total_bytes": int(sum(component_bytes.values())),
            "data_itemsize": int(matrix.data.dtype.itemsize),
            "index_itemsize": int(
                matrix.indices.dtype.itemsize if name != "coo" else matrix.row.dtype.itemsize
            ),
            "matvec_mean_ms": timed_mean_ms(matrix, vector, repeats),
        }
    csr_bytes = formats["csr"]["total_bytes"]
    for values_dict in formats.values():
        values_dict["memory_ratio_vs_csr"] = float(values_dict["total_bytes"] / csr_bytes)
        values_dict["matvec_ratio_vs_csr"] = float(
            values_dict["matvec_mean_ms"] / formats["csr"]["matvec_mean_ms"]
        )
    return {
        "rows": rows,
        "categories": categories,
        "repeats": repeats,
        "profile": "one-hot high-cardinality",
        "formats": formats,
        "interpretation": {
            "csr": "best default for row slicing and row-oriented model pipelines",
            "coo": "construction-friendly triplets; convert before repeated arithmetic",
            "csc": "column-oriented operations and column slicing; indptr scales with columns",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=10_000)
    parser.add_argument("--categories", type=int, default=1_000)
    parser.add_argument("--repeats", type=int, default=50)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("reports/categorical-benchmark/sparse-format-comparison.json"),
    )
    args = parser.parse_args()
    result = measure(args.rows, args.categories, args.repeats)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
