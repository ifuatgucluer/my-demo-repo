#!/usr/bin/env bash
set -euo pipefail

PYTHON_BIN="${PYTHON_BIN:-python3}"
BENCHMARK_MIN_ROUNDS="${BENCHMARK_MIN_ROUNDS:-5}"

exec "$PYTHON_BIN" -m pytest tests/benchmarks/test_categorical_pipeline_benchmark.py \
  --benchmark-only \
  --benchmark-min-rounds="$BENCHMARK_MIN_ROUNDS" \
  --benchmark-sort=mean \
  --benchmark-columns=min,mean,median,max,rounds \
  "$@"
