#!/usr/bin/env python3
"""Read-only PR approval/merge readiness simulation.

This script never submits a GitHub review, changes labels, enables auto-merge,
or merges a pull request. It reads PR metadata with gh and evaluates a
hypothetical independent maintainer approval.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def get_pr(repo: str, number: int) -> dict[str, Any]:
    if not shutil.which("gh"):
        raise RuntimeError("GitHub CLI (gh) is required for read-only PR inspection")
    command = [
        "gh", "pr", "view", str(number), "--repo", repo,
        "--json", "number,state,isDraft,baseRefName,headRefName,labels,reviewDecision,mergeStateStatus,autoMergeRequest,statusCheckRollup,reviews",
    ]
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def build_report(pr: dict[str, Any], maintainer: str) -> dict[str, Any]:
    checks = pr.get("statusCheckRollup") or []
    check_results = []
    for check in checks:
        check_results.append({
            "name": check.get("name") or check.get("context"),
            "status": check.get("status"),
            "conclusion": check.get("conclusion"),
            "passed": check.get("conclusion") in {"SUCCESS", "NEUTRAL"},
        })
    labels = {label.get("name") for label in pr.get("labels", [])}
    reviews = pr.get("reviews") or []
    actual_approval = any(review.get("state") == "APPROVED" for review in reviews)
    checks_passed = bool(check_results) and all(item["passed"] for item in check_results)
    simulated_approval = {
        "author": maintainer,
        "state": "APPROVED",
        "simulated": True,
        "submitted_to_github": False,
    }
    prerequisites = {
        "independent_maintainer_approval": simulated_approval["simulated"],
        "actual_github_approval_present": actual_approval,
        "all_required_checks_passed": checks_passed,
        "automerge_label_present": "automerge" in labels,
        "target_is_main": pr.get("baseRefName") == "main",
        "auto_merge_request_present": bool(pr.get("autoMergeRequest")),
    }
    merge_ready = all([
        prerequisites["independent_maintainer_approval"],
        prerequisites["all_required_checks_passed"],
        prerequisites["automerge_label_present"],
        prerequisites["target_is_main"],
    ])
    return {
        "mode": "read-only-dry-run",
        "warning": "No GitHub review, label, auto-merge request, or merge was submitted.",
        "pull_request": {
            "number": pr.get("number"),
            "state": pr.get("state"),
            "base": pr.get("baseRefName"),
            "head": pr.get("headRefName"),
            "merge_state": pr.get("mergeStateStatus"),
        },
        "simulated_review": simulated_approval,
        "prerequisites": prerequisites,
        "checks": check_results,
        "merge_ready_in_simulation": merge_ready,
        "next_action": (
            "Ask an independent maintainer to approve and rerun checks; then use the guarded merge helper."
            if not merge_ready else
            "Simulation is ready; a maintainer must still perform the explicitly authorized merge."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pr", type=int, default=6)
    parser.add_argument("--repo", default="ifuatgucluer/my-demo-repo")
    parser.add_argument("--maintainer", default="independent-maintainer@example.invalid")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        report = build_report(get_pr(args.repo, args.pr), args.maintainer)
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError, RuntimeError) as exc:
        print(f"read-only PR inspection failed: {exc}", file=sys.stderr)
        return 2
    payload = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
