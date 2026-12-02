#!/usr/bin/env python3
"""Explainable household budget health and daily-life spending planner."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def _positive_amount(item: dict[str, Any], field: str = "amount") -> float:
    value = float(item.get(field, 0))
    if value < 0:
        raise ValueError(f"{field} cannot be negative.")
    return value


def analyze_budget(payload: dict[str, Any]) -> dict[str, Any]:
    """Analyze a monthly household budget using transparent rules.

    Input amounts are monthly and must use the same currency. This tool is
    decision support, not financial advice or a credit assessment.
    """
    income = sum(_positive_amount(item) for item in payload.get("income", []))
    expenses = payload.get("expenses", [])
    expense_total = sum(_positive_amount(item) for item in expenses)
    essential_total = sum(_positive_amount(item) for item in expenses if item.get("essential", False))
    discretionary_total = expense_total - essential_total
    debt_payments = sum(_positive_amount(item, "monthly_payment") for item in payload.get("debts", []))
    subscriptions = [item for item in expenses if item.get("recurring", False)]
    subscription_total = sum(_positive_amount(item) for item in subscriptions)
    total_outflow = expense_total + debt_payments
    monthly_surplus = income - total_outflow
    savings_rate = monthly_surplus / income if income else None
    reserve = _positive_amount({"amount": payload.get("emergency_fund", 0)})
    runway = reserve / essential_total if essential_total else None

    category_totals: dict[str, float] = {}
    for item in expenses:
        category = str(item.get("category", "uncategorized"))
        category_totals[category] = category_totals.get(category, 0.0) + _positive_amount(item)
    budget_limits = {str(key): float(value) for key, value in payload.get("category_budgets", {}).items()}
    if any(value < 0 for value in budget_limits.values()):
        raise ValueError("Category budgets cannot be negative.")
    overspending = [
        {"category": category, "spent": round(amount, 2), "budget": round(budget_limits[category], 2), "over": round(amount - budget_limits[category], 2)}
        for category, amount in category_totals.items()
        if category in budget_limits and amount > budget_limits[category]
    ]

    alerts: list[dict[str, Any]] = []
    if income <= 0:
        alerts.append({"code": "NO_INCOME", "message": "No positive monthly income was supplied.", "weight": 40})
    if monthly_surplus < 0:
        alerts.append({"code": "DEFICIT", "message": "Monthly expenses and debt payments exceed income.", "weight": 40})
    if savings_rate is not None and 0 <= savings_rate < 0.1:
        alerts.append({"code": "LOW_SAVINGS", "message": "Monthly surplus is below 10% of income.", "weight": 15})
    if runway is not None and runway < 3:
        alerts.append({"code": "LOW_RESERVE", "message": "Emergency fund covers less than three months of essential expenses.", "weight": 20})
    if debt_payments > income * 0.35 if income else debt_payments > 0:
        alerts.append({"code": "DEBT_PRESSURE", "message": "Monthly debt payments exceed the 35% income screening threshold.", "weight": 25})
    if overspending:
        alerts.append({"code": "CATEGORY_OVERSPEND", "message": "One or more planned spending categories exceed their budgets.", "weight": 10})

    score = min(100, sum(item["weight"] for item in alerts))
    level = "critical" if score >= 60 else "high" if score >= 35 else "medium" if score >= 15 else "low"
    recommendations = []
    if overspending:
        recommendations.append("Review the highest category overages and set a weekly spending cap.")
    if subscription_total:
        recommendations.append(f"Review recurring subscriptions totaling {subscription_total:.2f} per month and cancel unused services.")
    if runway is not None and runway < 3:
        recommendations.append("Build an emergency reserve gradually before increasing discretionary spending.")
    if monthly_surplus < 0:
        recommendations.append("Create a deficit-reduction plan by prioritizing essential costs and renegotiating repayment dates.")
    if not recommendations:
        recommendations.append("Keep a monthly review routine and reconcile planned spending with actual bank transactions.")

    return {
        "currency": payload.get("currency", "unspecified"),
        "monthly_income": round(income, 2),
        "monthly_expenses": round(expense_total, 2),
        "monthly_debt_payments": round(debt_payments, 2),
        "monthly_outflow": round(total_outflow, 2),
        "monthly_surplus": round(monthly_surplus, 2),
        "savings_rate": round(savings_rate, 6) if savings_rate is not None else None,
        "essential_expenses": round(essential_total, 2),
        "discretionary_expenses": round(discretionary_total, 2),
        "recurring_subscriptions": round(subscription_total, 2),
        "emergency_fund": round(reserve, 2),
        "emergency_runway_months": round(runway, 2) if runway is not None else None,
        "category_totals": {key: round(value, 2) for key, value in sorted(category_totals.items())},
        "category_overspending": overspending,
        "risk": {"score": score, "level": level, "alerts": alerts},
        "recommendations": recommendations[:5],
        "assumptions": ["All amounts are monthly and use the same currency.", "Thresholds are screening heuristics and not personalized financial advice."],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", default="reports/daily_budget_report.json")
    args = parser.parse_args()
    report = analyze_budget(json.loads(Path(args.input).read_text(encoding="utf-8")))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"Saved budget report to: {output.resolve()}")


if __name__ == "__main__":
    main()
