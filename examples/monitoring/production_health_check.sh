#!/usr/bin/env bash
set -euo pipefail

PRODUCTION_URL="${1:-${PRODUCTION_URL:-}}"
ALERT_WEBHOOK_URL="${ALERT_WEBHOOK_URL:-}"
if [[ -z "$PRODUCTION_URL" ]]; then
  echo "Usage: $0 https://service.example.com" >&2
  exit 2
fi

if curl --fail --silent --show-error --retry 3 --retry-delay 3 "$PRODUCTION_URL/health" >/dev/null; then
  echo "Production health check passed: $PRODUCTION_URL/health"
  exit 0
fi

message="Finance automation production health check failed: ${PRODUCTION_URL}/health"
echo "$message" >&2
if [[ -n "$ALERT_WEBHOOK_URL" ]]; then
  payload=$(printf '{"text":"%s"}' "$message")
  curl --fail-with-body --silent --show-error \
    -X POST -H 'Content-Type: application/json' \
    --data "$payload" "$ALERT_WEBHOOK_URL"
else
  echo "ALERT_WEBHOOK_URL is not set; no external alert was sent." >&2
fi
exit 1
