#!/usr/bin/env python3
"""Simulate finance automation Prometheus alerts without network or production access."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def evaluate(*, status: int, duration: float, failures: int, total: int) -> dict[str, object]:
    if status not in {0, 1}:
        raise ValueError("status must be 0 or 1")
    if duration < 0 or failures < 0 or total < 0:
        raise ValueError("duration, failures, and total must be non-negative")
    failure_ratio = failures / total if total else 0.0
    return {
        "metrics": {
            "finance_automation_health_status": status,
            "finance_automation_health_check_duration_seconds": duration,
            "finance_automation_health_check_failures_total": failures,
            "finance_automation_health_check_total": total,
        },
        "alerts": {
            "FinanceAutomationHealthCheckFailed": status == 0,
            "FinanceAutomationHealthCheckSlow": duration > 2,
        },
        "dashboard": {
            "health_status": "healthy" if status == 1 else "failed",
            "failure_ratio_percent": round(failure_ratio * 100, 2),
        },
        "policy": "Simulation only; no Prometheus, Grafana, webhook, cron, or production request is made.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", type=int, choices=[0, 1], default=1)
    parser.add_argument("--duration", type=float, default=0.4)
    parser.add_argument("--failures", type=int, default=0)
    parser.add_argument("--total", type=int, default=10)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = evaluate(status=args.status, duration=args.duration, failures=args.failures, total=args.total)
    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
