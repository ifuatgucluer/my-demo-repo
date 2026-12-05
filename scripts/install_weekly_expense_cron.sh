#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "${1:-.}" && pwd)"
VENV_PYTHON="${2:-$REPO_ROOT/.venv/bin/python}"
ENV_FILE="${3:-$REPO_ROOT/.env}"
CRON_MARKER="# my-demo-repo weekly expense report"

if [[ ! -x "$VENV_PYTHON" ]]; then
  echo "Python executable not found or not executable: $VENV_PYTHON" >&2
  exit 1
fi
if [[ ! -f "$ENV_FILE" ]]; then
  echo "Environment file not found: $ENV_FILE" >&2
  exit 1
fi

for variable in SMTP_HOST REPORT_EMAIL_TO; do
  if ! grep -qE "^${variable}=" "$ENV_FILE"; then
    echo "Missing required environment variable in $ENV_FILE: $variable" >&2
    exit 1
  fi
done

CRON_LINE="0 8 * * 1 cd $REPO_ROOT && /usr/bin/flock -n /tmp/weekly-expense-report.lock /usr/bin/env bash -c '. $ENV_FILE && mkdir -p reports/weekly && $VENV_PYTHON python/ai_expense_categorizer.py --input data/simulated/daily_transactions_sample.json --output reports/weekly/expense_categories.json && $VENV_PYTHON python/daily_transaction_monitor.py --input data/simulated/daily_transactions_sample.json --output reports/weekly/transaction_monitor.json && $VENV_PYTHON python/visualize_expense_categories.py --report reports/weekly/expense_categories.json --output reports/weekly/expense_categories.png && $VENV_PYTHON python/send_monthly_expense_email.py --report reports/weekly/expense_categories.json --chart reports/weekly/expense_categories.png --attachment reports/weekly/transaction_monitor.json --subject \"Weekly expense report\"' >> $REPO_ROOT/reports/weekly_expense_cron.log 2>&1 $CRON_MARKER"

CURRENT="$(crontab -l 2>/dev/null || true)"
FILTERED="$(printf '%s\n' "$CURRENT" | grep -vF "$CRON_MARKER" || true)"
printf '%s\n%s\n' "$FILTERED" "$CRON_LINE" | sed '/^$/N;/^\n$/d' | crontab -
echo "Installed weekly expense cron for $REPO_ROOT at 08:00 every Monday."
