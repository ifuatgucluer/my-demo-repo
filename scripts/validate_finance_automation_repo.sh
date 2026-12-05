#!/usr/bin/env bash
set -euo pipefail

ROOT="${1:-.}"
ROOT="$(cd "$ROOT" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-$ROOT/.venv/bin/python}"
if [[ ! -x "$PYTHON_BIN" ]]; then
  PYTHON_BIN="${PYTHON_BIN_FALLBACK:-python3}"
fi

cd "$ROOT"
[[ -f pytest.ini || -d tests ]] || { echo "No pytest project found in $ROOT" >&2; exit 1; }

for installer in scripts/install_weekly_expense_cron.sh scripts/install_monthly_expense_cron.sh; do
  if [[ -f "$installer" ]]; then
    bash -n "$installer"
  fi
done

git diff --check
"$PYTHON_BIN" -m pytest -q

if [[ "${RUN_COVERAGE:-0}" == "1" ]]; then
  "$PYTHON_BIN" -m pytest -q --cov=python --cov-report=term-missing
fi

echo "Finance automation repository validation passed."
