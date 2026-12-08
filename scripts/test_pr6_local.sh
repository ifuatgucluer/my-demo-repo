#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-$REPO_ROOT/.venv/bin/python}"
if [[ ! -x "$PYTHON_BIN" ]]; then
  PYTHON_BIN="${PYTHON_BIN_FALLBACK:-python3}"
fi

cd "$REPO_ROOT"
echo "[1/4] Python: $PYTHON_BIN"
"$PYTHON_BIN" --version

echo "[2/4] Shell syntax and whitespace"
bash -n scripts/install_weekly_expense_cron.sh
bash -n scripts/validate_release_workflow_act.sh
bash -n scripts/simulate_production_rollback.sh
bash -n examples/monitoring/production_health_check.sh
git diff --check

echo "[3/4] Test suite"
"$PYTHON_BIN" -m pytest -q

if [[ "${RUN_COVERAGE:-0}" == "1" ]]; then
  echo "[optional] Coverage"
  "$PYTHON_BIN" -m pytest -q --cov=python --cov-report=term-missing
fi

echo "[4/4] Example JSON contract and monitor smoke test"
"$PYTHON_BIN" - <<'PY'
import json
from pathlib import Path

sample = json.loads(Path("examples/transaction_monitor_sample.json").read_text(encoding="utf-8"))
required = {
    "transactions_analyzed",
    "merchant_count",
    "recurring_payments",
    "amount_anomalies",
    "anomaly_count",
    "policy",
}
missing = required.difference(sample)
if missing:
    raise SystemExit(f"Missing sample fields: {sorted(missing)}")
print(f"Sample contract OK; anomaly_count={sample['anomaly_count']}")
PY

echo "Local PR validation passed."
