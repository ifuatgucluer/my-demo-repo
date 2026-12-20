#!/usr/bin/env bash
set -euo pipefail

FAIL_AT="${FAIL_AT:-health-check}"
AUDIT_FILE="${AUDIT_FILE:-/tmp/finance-automation-rollback-drill.log}"

usage() {
  cat <<'USAGE'
Usage: scripts/simulate_production_rollback.sh [--fail-at STEP] [--audit-file PATH]

Safe by default: performs no deployment, cron, database, SMTP, or webhook action.
Valid steps: stop-job, verify-checksum, redeploy-previous, health-check, reenable-cron
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --fail-at) FAIL_AT="${2:?missing step}"; shift 2 ;;
    --audit-file) AUDIT_FILE="${2:?missing path}"; shift 2 ;;
    --help|-h) usage; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

case "$FAIL_AT" in
  stop-job|verify-checksum|redeploy-previous|health-check|reenable-cron) ;;
  *) echo "Invalid --fail-at value: $FAIL_AT" >&2; exit 2 ;;
esac

mkdir -p "$(dirname "$AUDIT_FILE")"
: > "$AUDIT_FILE"
log_step() {
  local step="$1"
  printf '%s DRY-RUN step=%s fail_at=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$step" "$FAIL_AT" | tee -a "$AUDIT_FILE"
  if [[ "$step" == "$FAIL_AT" ]]; then
    printf '%s DRY-RUN simulated failure at %s; rollback remains simulated.\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$step" | tee -a "$AUDIT_FILE"
    return 1
  fi
}

cat <<'NOTICE'
Finance automation rollback drill (DRY-RUN)
No production command, cron change, artifact deployment, SMTP request, or webhook call will be executed.
NOTICE

for step in stop-job verify-checksum redeploy-previous health-check reenable-cron; do
  if ! log_step "$step"; then
    echo "Drill stopped safely after simulated failure. Audit: $AUDIT_FILE"
    exit 0
  fi
done

echo "Rollback drill completed safely. Audit: $AUDIT_FILE"
