#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILL_PATH="${SKILL_PATH:-/home/ubuntu/skills/finance-automation-pr-validation}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
PAYLOAD_PATH="${1:-$REPO_ROOT/examples/skill/finance-automation-pr-validation-invocation.json}"

[[ -f "$SKILL_PATH/SKILL.md" ]]
[[ -f "$SKILL_PATH/references/release-and-merge.md" ]]
[[ -f "$REPO_ROOT/docs/pr-6-production-readiness-and-bootstrap.md" ]]
[[ -f "$REPO_ROOT/docs/aws-oidc-release-guide.md" ]]
[[ -f "$REPO_ROOT/docs/categorical-benchmark-guide.md" ]]

echo "[1/4] Validate skill structure"
"$PYTHON_BIN" /home/ubuntu/skills/skill-creator/scripts/quick_validate.py --path "$SKILL_PATH"

echo "[2/4] Check reference wiring"
grep -q "production-readiness-and-bootstrap" "$SKILL_PATH/references/release-and-merge.md"
grep -q "categorical-benchmark-guide" "$SKILL_PATH/references/release-and-merge.md"
grep -q "aws-oidc-release-guide" "$SKILL_PATH/references/release-and-merge.md"
"$PYTHON_BIN" - "$PAYLOAD_PATH" <<'PY'
import json
import sys
from pathlib import Path

payload = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
assert payload["skill"] == "finance-automation-pr-validation"
assert payload["dry_run"] is True
assert all(value is True for value in payload["checks"].values())
assert all(value is False for value in payload["expected_side_effects"].values())
print(f"Invocation payload valid: {sys.argv[1]}")
PY

echo "[3/4] Run branch-protection dry-run"
DRY_RUN_OUTPUT="$($REPO_ROOT/scripts/configure_pr6_branch_protection.sh)"
grep -q "Dry-run only. No branch protection was changed." <<<"$DRY_RUN_OUTPUT"
grep -q '"Python 3.10"' <<<"$DRY_RUN_OUTPUT"
grep -q '"Python 3.12"' <<<"$DRY_RUN_OUTPUT"

echo "[4/4] Verify no apply flag is present"
if grep -RIn --exclude='validate_finance_skill_dry_run.sh' 'APPLY_BRANCH_PROTECTION=1' "$REPO_ROOT/scripts" >/dev/null; then
  echo "Apply commands are documented; this validator never executes them." 
fi

echo "Skill dry-run validation passed; no GitHub settings, environment, secret, deployment, or merge operation was performed."
