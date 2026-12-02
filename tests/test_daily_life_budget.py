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


def test_zero_income_and_no_essential_costs_are_reported_without_division_errors() -> None:
    report = analyze_budget({
        "income": [],
        "expenses": [{"category": "gift", "amount": 0}],
        "debts": [],
        "emergency_fund": 0,
    })
    assert report["monthly_income"] == 0
    assert report["monthly_surplus"] == 0
    assert report["savings_rate"] is None
    assert report["emergency_runway_months"] is None
    assert report["risk"]["level"] == "high"
    assert any(alert["code"] == "NO_INCOME" for alert in report["risk"]["alerts"])


def test_threshold_boundaries_do_not_create_false_positive_alerts() -> None:
    report = analyze_budget({
        "income": [{"amount": 10000}],
        "expenses": [
            {"category": "essential", "amount": 6000, "essential": True},
            {"category": "planned", "amount": 500},
        ],
        "debts": [{"monthly_payment": 3500}],
        "category_budgets": {"planned": 500},
        "emergency_fund": 18000,
    })
    assert report["savings_rate"] == 0
    assert report["category_overspending"] == []
    assert not any(alert["code"] == "DEBT_PRESSURE" for alert in report["risk"]["alerts"])
    assert not any(alert["code"] == "CATEGORY_OVERSPEND" for alert in report["risk"]["alerts"])


def test_negative_debt_payment_is_rejected() -> None:
    with pytest.raises(ValueError, match="cannot be negative"):
        analyze_budget({"income": [{"amount": 1000}], "debts": [{"monthly_payment": -1}]})


def test_multiple_income_sources_and_repeated_categories_are_aggregated() -> None:
    report = analyze_budget({
        "income": [{"amount": 1500}, {"amount": 500}],
        "expenses": [
            {"category": "food", "amount": 100},
            {"category": "food", "amount": 250, "recurring": True},
        ],
        "debts": [{"monthly_payment": 100}],
        "category_budgets": {"food": 350},
        "emergency_fund": 1000,
    })
    assert report["monthly_income"] == 2000
    assert report["category_totals"] == {"food": 350}
    assert report["category_overspending"] == []
    assert report["recurring_subscriptions"] == 250
    assert report["monthly_surplus"] == 1550
