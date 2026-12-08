#!/usr/bin/env bash
set -euo pipefail

PR_NUMBER="${1:-6}"
REPOSITORY="${GITHUB_REPOSITORY:-ifuatgucluer/my-demo-repo}"

if [[ "${EXECUTE_MERGE:-0}" != "1" ]]; then
  cat <<EOF
Dry-run only. No merge was requested.

Review and checks:
  gh pr view $PR_NUMBER --repo $REPOSITORY
  gh pr checks $PR_NUMBER --repo $REPOSITORY

After an independent maintainer has approved the PR and required checks are green,
run this exact command with a maintainer-authenticated gh session:
  EXECUTE_MERGE=1 bash $0 $PR_NUMBER
EOF
  exit 0
fi

if [[ "${MAINTAINER_CONFIRMATION:-}" != "MERGE-PR-${PR_NUMBER}" ]]; then
  echo "Set MAINTAINER_CONFIRMATION=MERGE-PR-${PR_NUMBER} to confirm the merge." >&2
  exit 2
fi

gh pr checks "$PR_NUMBER" --repo "$REPOSITORY"
gh pr merge "$PR_NUMBER" --repo "$REPOSITORY" --squash --delete-branch=false
