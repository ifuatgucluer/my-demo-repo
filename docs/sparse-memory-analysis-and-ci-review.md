

## Byte-level mechanics

For this run, the dense matrix has `10.000.000` cells. Dense `float64` uses `8` bytes per cell, so the formula is:

```text
10.000.000 cells × 8 bytes = 80.000.000 bytes
```

The theoretical dense `float32` comparison uses `4` bytes per cell:

```text
10.000.000 cells × 4 bytes = 40.000.000 bytes
```

The sparse CSR output stores only the `10.000` non-zero values plus index metadata:

```text
(data)    10.000 × 4 bytes = 40.000 bytes
(indices) 10.000 × 4 bytes = 40.000 bytes
(indptr)  10.001 × 4 bytes = 40.004 bytes
-----------------------------------------
CSR total                    120.004 bytes
```

`indptr` has one entry per row plus a final boundary entry, so its length is `rows + 1`. The measured sparse metadata is `80.004` bytes and the value array is `40.000` bytes. The JSON now records each component, its item size, the number of dense elements, and both dense formulas. This makes a future change to index dtype or matrix shape visible instead of hiding it inside one total.

The dense-to-sparse ratio is calculated as:

```text
80.000.000 / 120.004 = 666,6444×
```

The sparse-to-dense fraction is:

```text
120.004 / 80.000.000 = 0,00150005 = %0,150005
```

The gain has two independent causes. Sparse storage removes the `9.990.000` zero cells. `float32` halves the size of each stored numeric value relative to `float64`; it does not remove index metadata or make a dense matrix sparse by itself.

## How the 100× gate enforces the budget

`check_sparse_memory_budget.py` is a read-only gate. It does not rewrite the report, change GitHub settings, or deploy anything.

1. `load_report()` parses JSON and requires the dimensions, density, component byte counts, item sizes, totals, and reduction ratio.
2. It rejects missing fields, wrong types, non-positive dimensions, invalid density, non-finite numbers, dense output that is not larger than sparse output, inconsistent CSR component totals, and incorrect dense byte formulas. Invalid input returns exit code `2`.
3. `evaluate()` compares `dense_float64_to_sparse_reduction_ratio` to `--minimum-reduction-ratio`, which defaults to `100.0`.
4. It also recomputes `sparse_float32_bytes / dense_float64_bytes` and rejects a mismatched declared ratio.
5. A valid report below the threshold returns exit code `1`; a valid report at or above the threshold returns exit code `0`.

The current report passes at `666,64×`. A report with `1,20×` fails the budget. A report with `NaN` or inconsistent component totals is rejected as invalid before the threshold comparison.
