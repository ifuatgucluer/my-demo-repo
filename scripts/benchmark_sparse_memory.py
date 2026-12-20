#!/usr/bin/env python3
"""Compare dense and sparse one-hot memory for a high-cardinality profile."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.preprocessing import OneHotEncoder


def measure(rows: int, categories: int) -> dict[str, object]:
    values = np.arange(rows, dtype=np.int64) % categories
    frame = pd.DataFrame({"MerchantSegment": [f"segment-{value}" for value in values]})
    sparse_encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=True, dtype=np.float32)
    dense_encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=False, dtype=np.float64)
    sparse = sparse_encoder.fit_transform(frame)
    dense = dense_encoder.fit_transform(frame)
    sparse_data_bytes = int(sparse.data.nbytes)
    sparse_indices_bytes = int(sparse.indices.nbytes)
    sparse_indptr_bytes = int(sparse.indptr.nbytes)
    sparse_bytes = int(sparse_data_bytes + sparse_indices_bytes + sparse_indptr_bytes)
    dense_bytes = int(dense.nbytes)
    dense_elements = int(rows * categories)
    return {
        "rows": rows,
        "categories": categories,
        "shape": list(sparse.shape),
        "nnz": int(sparse.nnz),
        "density": float(sparse.nnz / (sparse.shape[0] * sparse.shape[1])),
        "dense_elements": dense_elements,
        "sparse_data_bytes": sparse_data_bytes,
        "sparse_indices_bytes": sparse_indices_bytes,
        "sparse_indptr_bytes": sparse_indptr_bytes,
        "sparse_metadata_bytes": int(sparse_indices_bytes + sparse_indptr_bytes),
        "sparse_float32_bytes": sparse_bytes,
        "dense_float64_bytes": dense_bytes,
        "dense_float32_theoretical_bytes": int(rows * categories * np.dtype(np.float32).itemsize),
        "sparse_data_itemsize": int(sparse.data.dtype.itemsize),
        "sparse_indices_itemsize": int(sparse.indices.dtype.itemsize),
        "sparse_indptr_itemsize": int(sparse.indptr.dtype.itemsize),
        "dense_float64_itemsize": int(dense.dtype.itemsize),
        "dense_float32_itemsize": int(np.dtype(np.float32).itemsize),
        "sparse_vs_dense_float64_ratio": float(sparse_bytes / dense_bytes),
        "dense_float64_to_sparse_reduction_ratio": float(dense_bytes / sparse_bytes),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=10_000)
    parser.add_argument("--categories", type=int, default=1_000)
    parser.add_argument("--output", type=Path, default=Path("reports/categorical-benchmark/sparse-memory-comparison.json"))
    args = parser.parse_args()
    result = measure(args.rows, args.categories)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
