#!/usr/bin/env python3
"""Visualize monthly expense totals by predicted category."""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def monthly_category_totals(report: dict[str, Any]) -> dict[str, dict[str, float]]:
    """Aggregate categorized transactions by YYYY-MM and predicted category."""
    totals: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for transaction in report.get("transactions", []):
        transaction_date = str(transaction.get("date", ""))
        category = str(transaction.get("predicted_category", "other"))
        if len(transaction_date) < 7 or transaction_date[4] != "-":
            raise ValueError("Each transaction requires an ISO date for monthly visualization.")
        month = transaction_date[:7]
        amount = float(transaction.get("amount", 0))
        if amount < 0:
            raise ValueError("Transaction amount cannot be negative.")
        totals[month][category] += amount
    return {
        month: {category: round(amount, 2) for category, amount in sorted(categories.items())}
        for month, categories in sorted(totals.items())
    }


def create_monthly_category_chart(report_path: Path, output_path: Path, *, title: str = "Monthly Expense Categories") -> dict[str, dict[str, float]]:
    """Create a stacked bar chart and return the aggregated values."""
    report = json.loads(report_path.read_text(encoding="utf-8"))
    monthly = monthly_category_totals(report)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    months = list(monthly)
    categories = sorted({category for values in monthly.values() for category in values})
    figure, axis = plt.subplots(figsize=(11, 6))
    bottom = [0.0] * len(months)
    for category in categories:
        values = [monthly[month].get(category, 0.0) for month in months]
        axis.bar(months, values, bottom=bottom, label=category)
        bottom = [left + value for left, value in zip(bottom, values)]
    axis.set_title(title)
    axis.set_xlabel("Month")
    axis.set_ylabel("Expense amount")
    axis.grid(axis="y", alpha=0.25)
    if categories:
        axis.legend(title="Category", bbox_to_anchor=(1.02, 1), loc="upper left")
    figure.tight_layout()
    figure.savefig(output_path, dpi=150)
    plt.close(figure)
    return monthly


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True, help="Generated expense categorization JSON report")
    parser.add_argument("--output", default="reports/monthly_expense_categories.png")
    args = parser.parse_args()
    monthly = create_monthly_category_chart(Path(args.report), Path(args.output))
    print(json.dumps({"months": list(monthly), "output": str(Path(args.output).resolve())}, ensure_ascii=False))


if __name__ == "__main__":
    main()
