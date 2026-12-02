from __future__ import annotations

import json
from pathlib import Path

import pytest

from daily_life_budget_planner import analyze_budget


def test_budget_analyzer_reports_common_household_pressures() -> None:
    report = analyze_budget({
        "currency": "TRY",
        "income": [{"amount": 10000}],
        "expenses": [
            {"category": "rent", "amount": 5000, "essential": True},
            {"category": "food", "amount": 2500, "essential": True},
            {"category": "streaming", "amount": 600, "recurring": True},
            {"category": "shopping", "amount": 1800},
        ],
        "debts": [{"monthly_payment": 1000}],
        "category_budgets": {"food": 2000, "shopping": 1200},
        "emergency_fund": 5000,
    })
    assert report["monthly_income"] == 10000
    assert report["monthly_outflow"] == 10900
    assert report["monthly_surplus"] == -900
    assert report["recurring_subscriptions"] == 600
    assert report["category_overspending"]
    assert report["risk"]["level"] == "critical"
    assert len(report["recommendations"]) >= 2


def test_budget_analyzer_identifies_healthy_budget() -> None:
    report = analyze_budget({
        "income": [{"amount": 20000}],
        "expenses": [{"category": "rent", "amount": 6000, "essential": True}],
        "debts": [],
        "emergency_fund": 30000,
    })
    assert report["monthly_surplus"] == 14000
    assert report["savings_rate"] == 0.7
    assert report["emergency_runway_months"] == 5
    assert report["risk"]["level"] == "low"


def test_budget_analyzer_rejects_negative_values() -> None:
    with pytest.raises(ValueError, match="cannot be negative"):
        analyze_budget({"income": [{"amount": -1}], "expenses": []})
    with pytest.raises(ValueError, match="Category budgets"):
        analyze_budget({"income": [], "expenses": [], "category_budgets": {"food": -1}})


def test_daily_budget_sample_is_json_serializable() -> None:
    sample = json.loads(Path("data/simulated/daily_budget_sample.json").read_text(encoding="utf-8"))
    report = analyze_budget(sample)
    assert report["currency"] == "TRY"
    assert "risk" in report and "assumptions" in report
    json.dumps(report)
