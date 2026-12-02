"""Explainable financial early-warning rules."""
from __future__ import annotations

from typing import Any


def assess_risk(metrics: dict[str, Any]) -> dict[str, Any]:
    """Score risk using documented threshold rules, not a black-box prediction."""
    alerts: list[dict[str, Any]] = []

    def add(code: str, message: str, severity: str, weight: int) -> None:
        alerts.append({"code": code, "message": message, "severity": severity, "weight": weight})

    overdue_ratio = float(metrics.get("overdue_ratio", 0))
    if overdue_ratio >= 0.5:
        add("OVERDUE_CRITICAL", "Outstanding overdue obligations exceed 50%.", "critical", 30)
    elif overdue_ratio >= 0.25:
        add("OVERDUE_HIGH", "Outstanding overdue obligations exceed 25%.", "high", 20)
    elif overdue_ratio >= 0.1:
        add("OVERDUE_WATCH", "Outstanding overdue obligations exceed 10%.", "medium", 10)

    cash_coverage = metrics.get("cash_to_short_term_due")
    if cash_coverage is not None:
        cash_coverage = float(cash_coverage)
        if cash_coverage < 0.5:
            add("LIQUIDITY_CRITICAL", "Cash covers less than half of 90-day obligations.", "critical", 30)
        elif cash_coverage < 1:
            add("LIQUIDITY_HIGH", "Cash does not fully cover 90-day obligations.", "high", 20)

    projected = [float(item.get("projected_cash", 0)) for item in metrics.get("cash_projections", [])]
    if any(value < 0 for value in projected):
        add("CASH_GAP", "At least one cash-flow horizon projects a negative balance.", "critical", 30)
    elif projected and min(projected) < float(metrics.get("starting_cash", 0)) * 0.25:
        add("CASH_PRESSURE", "Projected cash falls below 25% of starting cash.", "medium", 10)

    break_even = metrics.get("break_even", {})
    if break_even.get("margin_of_safety_ratio") is not None and float(break_even["margin_of_safety_ratio"]) < 0.1:
        add("BREAK_EVEN_PRESSURE", "Planned production is close to break-even volume.", "high", 20)
    if float(metrics.get("debt_ratio", 0)) >= 0.7:
        add("LEVERAGE_HIGH", "Debt ratio is at or above 70%.", "high", 20)

    score = min(100, sum(item["weight"] for item in alerts))
    level = "critical" if score >= 60 else "high" if score >= 35 else "medium" if score >= 15 else "low"
    return {"risk_score": score, "risk_level": level, "alerts": alerts, "policy": "Weighted threshold rules; not a credit rating or regulatory determination."}
