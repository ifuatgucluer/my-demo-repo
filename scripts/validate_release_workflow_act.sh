#!/usr/bin/env bash
set -euo pipefail

ACT_BIN="${ACT_BIN:-act}"
WORKFLOW="${1:-examples/ci/finance-automation-release.yml}"
JOB="${ACT_JOB:-validate}"

if ! command -v "$ACT_BIN" >/dev/null 2>&1; then
  cat >&2 <<'MSG'
'act' is not installed or is not on PATH.
Install nektos/act and ensure Docker is running, then retry:
  ACT_BIN=act bash scripts/validate_release_workflow_act.sh
MSG
  exit 127
fi
if [[ ! -f "$WORKFLOW" ]]; then
  echo "Workflow file not found: $WORKFLOW" >&2
  exit 2
fi

# This runs only the validation job locally; it does not deploy production.
"$ACT_BIN" workflow_dispatch \
  --workflows "$WORKFLOW" \
  --job "$JOB" \
  --input deploy_production=false \
  --artifact-server-path "${ACT_ARTIFACT_PATH:-.act-artifacts}"
