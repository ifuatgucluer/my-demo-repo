#!/usr/bin/env bash
set -euo pipefail

PRODUCTION_URL="${1:-${PRODUCTION_URL:-}}"
ALERT_WEBHOOK_URL="${ALERT_WEBHOOK_URL:-}"
METRICS_FILE="${METRICS_FILE:-}"
CURL_RETRY_COUNT="${CURL_RETRY_COUNT:-3}"
CURL_RETRY_DELAY="${CURL_RETRY_DELAY:-3}"
if [[ -z "$PRODUCTION_URL" ]]; then
  echo "Usage: $0 https://service.example.com" >&2
  exit 2
fi

write_metrics() {
  local status="$1"
  local duration="$2"
  local failure_count="$3"
  [[ -z "$METRICS_FILE" ]] && return 0
  local timestamp
  timestamp="$(date +%s)"
  local temporary_file="${METRICS_FILE}.tmp.$$"
  mkdir -p "$(dirname "$METRICS_FILE")"
  cat > "$temporary_file" <<METRICS
# HELP finance_automation_health_status Health endpoint status: 1 for healthy, 0 for failed.
# TYPE finance_automation_health_status gauge
finance_automation_health_status $status
# HELP finance_automation_health_check_total Number of health checks performed.
# TYPE finance_automation_health_check_total counter
finance_automation_health_check_total 1
# HELP finance_automation_health_check_failures_total Number of failed health checks in this process.
# TYPE finance_automation_health_check_failures_total counter
finance_automation_health_check_failures_total $failure_count
# HELP finance_automation_health_check_duration_seconds Health check duration in seconds.
# TYPE finance_automation_health_check_duration_seconds gauge
finance_automation_health_check_duration_seconds $duration
# HELP finance_automation_health_check_timestamp_seconds Unix timestamp of the latest health check.
# TYPE finance_automation_health_check_timestamp_seconds gauge
finance_automation_health_check_timestamp_seconds $timestamp
METRICS
  mv "$temporary_file" "$METRICS_FILE"
}

start_time="$(date +%s%N)"
if curl --fail --silent --show-error --retry "$CURL_RETRY_COUNT" --retry-delay "$CURL_RETRY_DELAY" "$PRODUCTION_URL/health" >/dev/null; then
  end_time="$(date +%s%N)"
  duration="$(awk "BEGIN { printf \"%.3f\", ($end_time - $start_time) / 1000000000 }")"
  write_metrics 1 "$duration" 0
  echo "Production health check passed: $PRODUCTION_URL/health"
  exit 0
fi

end_time="$(date +%s%N)"
duration="$(awk "BEGIN { printf \"%.3f\", ($end_time - $start_time) / 1000000000 }")"
write_metrics 0 "$duration" 1
message="Finance automation production health check failed: ${PRODUCTION_URL}/health"
echo "$message" >&2
if [[ -n "$ALERT_WEBHOOK_URL" ]]; then
  payload=$(printf '{"text":"%s"}' "$message")
  if ! curl --fail-with-body --silent --show-error \
    -X POST -H 'Content-Type: application/json' \
    --data "$payload" "$ALERT_WEBHOOK_URL"; then
    echo "Alert webhook delivery failed." >&2
  fi
else
  echo "ALERT_WEBHOOK_URL is not set; no external alert was sent." >&2
fi
exit 1
