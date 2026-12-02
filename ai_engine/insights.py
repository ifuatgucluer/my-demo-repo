"""Transparent, deterministic management insights for the MVP."""
from __future__ import annotations

from typing import Any


def build_insights(
    *,
    debt: dict[str, Any],
    break_even: dict[str, Any],
    cash_flow: dict[str, Any],
    risk: dict[str, Any],
) -> dict[str, Any]:
    """Create an explainable summary, top risks, scenarios, and actions."""
    risks = sorted(risk.get("alerts", []), key=lambda item: item["weight"], reverse=True)
    recommendations = []
    if debt.get("overdue_ratio", 0) >= 0.1:
        recommendations.append("Prioritize overdue collections and renegotiate supplier due dates before adding new short-term debt.")
    if cash_flow.get("working_capital_need", 0) > 0:
        recommendations.append("Prepare a documented liquidity plan for the projected cash shortfall and test invoice-collection acceleration.")
    if break_even.get("margin_of_safety_ratio") is not None and break_even["margin_of_safety_ratio"] < 0.2:
        recommendations.append("Review contribution margin, product mix, and fixed-cost commitments because the safety margin is narrow.")
    if not recommendations:
        recommendations.append("Continue monthly monitoring and validate assumptions against bank, ERP, and management-accounting records.")
    base_90 = next((item["projected_cash"] for item in cash_flow["projections"] if item["days"] == 90), cash_flow["starting_cash"])
    return {
        "summary": f"Risk level is {risk['risk_level']} with a score of {risk['risk_score']}/100. The 90-day projected cash balance is {base_90:.2f}.",
        "top_three_risks": [item["message"] for item in risks[:3]],
        "scenarios": {
            "optimistic": {"cash_90d": round(base_90 * 1.15, 2), "assumption": "15% improvement versus base projected cash."},
            "base": {"cash_90d": round(base_90, 2), "assumption": "Historical average daily net flow continues."},
            "pessimistic": {"cash_90d": round(base_90 * 0.8, 2), "assumption": "20% deterioration versus base projected cash."},
        },
        "recommendations": recommendations[:5],
        "disclaimer": "This is an explainable rule-based analysis, not financial advice or a guaranteed forecast. Verify source data, dates, currency, and assumptions before decisions.",
    }
