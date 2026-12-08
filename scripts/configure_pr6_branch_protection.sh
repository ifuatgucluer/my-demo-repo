#!/usr/bin/env bash
set -euo pipefail

REPOSITORY="${GITHUB_REPOSITORY:-ifuatgucluer/my-demo-repo}"
BRANCH="${BRANCH:-main}"
APPLY="${APPLY_BRANCH_PROTECTION:-0}"
PAYLOAD_FILE="${TMPDIR:-/tmp}/pr6-branch-protection-${BRANCH}.json"

cat > "$PAYLOAD_FILE" <<'JSON'
{
  "required_status_checks": {
    "strict": true,
    "contexts": [
      "Python 3.10",
      "Python 3.11",
      "Python 3.12"
    ]
  },
  "enforce_admins": true,
  "required_pull_request_reviews": {
    "dismiss_stale_reviews": true,
    "require_code_owner_reviews": true,
    "required_approving_review_count": 1,
    "require_last_push_approval": true
  },
  "restrictions": null,
  "required_linear_history": true,
  "allow_force_pushes": false,
  "allow_deletions": false,
  "block_creations": false,
  "required_conversation_resolution": true
}
JSON

if [[ "$APPLY" != "1" ]]; then
  echo "Dry-run only. No branch protection was changed."
  echo "Repository: $REPOSITORY"
  echo "Branch:     $BRANCH"
  echo "Payload:    $PAYLOAD_FILE"
  cat "$PAYLOAD_FILE"
  echo
  echo "To apply after independent review:"
  echo "  APPLY_BRANCH_PROTECTION=1 bash $0"
  exit 0
fi

command -v gh >/dev/null || { echo "GitHub CLI (gh) is required." >&2; exit 2; }

printf 'Applying branch protection to %s:%s\n' "$REPOSITORY" "$BRANCH"
gh api \
  --method PUT \
  "repos/${REPOSITORY}/branches/${BRANCH}/protection" \
  --input "$PAYLOAD_FILE" \
  --header 'Accept: application/vnd.github+json'
