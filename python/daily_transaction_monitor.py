#!/usr/bin/env python3
"""Detect unusual and recurring household financial transactions."""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from datetime import date
from pathlib import Path
from statistics import mean, pstdev
from typing import Any


def _date(value: Any) -> date:
    return date.fromisoformat(str(value))


def monitor_transactions(transactions: list[dict[str, Any]], *, z_threshold: float = 2.0) -> dict[str, Any]:
    """Flag amount outliers and recurring merchant schedule changes."""
    if z_threshold <= 0:
        raise ValueError("z_threshold must be positive")
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in transactions:
        if not item.get("date") or not item.get("merchant"):
            raise ValueError("Each transaction requires date and merchant.")
        amount = float(item.get("amount", 0))
        if amount < 0:
            raise ValueError("Transaction amount cannot be negative.")
        groups[str(item["merchant"]).strip().lower()].append({**item, "amount": amount, "parsed_date": _date(item["date"])})
    recurring = []
    flagged = []
    for merchant, rows in groups.items():
        amounts = [row["amount"] for row in rows]
        average = mean(amounts)
        deviation = pstdev(amounts) if len(amounts) > 1 else 0.0
        for row in rows:
            z_score = (row["amount"] - average) / deviation if deviation else 0.0
            if len(rows) >= 2 and (z_score >= z_threshold or (average and row["amount"] >= average * 1.5)):
                flagged.append({"merchant": merchant, "date": row["date"], "amount": row["amount"], "reason": "amount_outlier", "z_score": round(z_score, 3)})
        if len(rows) >= 2:
            ordered = sorted(rows, key=lambda row: row["parsed_date"])
            gaps = [(right["parsed_date"] - left["parsed_date"]).days for left, right in zip(ordered, ordered[1:])]
            average_gap = mean(gaps)
            is_recurring = 20 <= average_gap <= 40 and (max(gaps) - min(gaps) <= 12)
            if is_recurring:
                latest = ordered[-1]
                expected = average
                recurring.append({
                    "merchant": merchant,
                    "occurrences": len(rows),
                    "average_amount": round(average, 2),
                    "average_interval_days": round(average_gap, 2),
                    "latest_amount": round(latest["amount"], 2),
                    "amount_change_ratio": round((latest["amount"] - expected) / expected, 6) if expected else None,
                    "review_required": latest["amount"] > expected * 1.1,
                })
    return {
        "transactions_analyzed": len(transactions),
        "merchant_count": len(groups),
        "recurring_payments": recurring,
        "amount_anomalies": flagged,
        "anomaly_count": len(flagged),
        "policy": "Merchant-level amount and calendar-gap heuristics; flags require human review and are not fraud determinations.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", default="reports/transaction_monitor.json")
    parser.add_argument("--z-threshold", type=float, default=2.0)
    args = parser.parse_args()
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    report = monitor_transactions(payload if isinstance(payload, list) else payload["transactions"], z_threshold=args.z_threshold)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
