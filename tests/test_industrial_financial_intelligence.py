from __future__ import annotations

import json
from pathlib import Path

import pytest

from ai_engine.insights import build_insights
from modules.break_even.analyzer import analyze_break_even
from modules.cash_flow.forecast import forecast_cash_flow
from modules.debt_analysis.analyzer import analyze_debt
from modules.early_warning.risk import assess_risk
from modules.sector_analysis.benchmark import benchmark_sectors
from sanayi_ekonomi_ai import analyze_company


def test_debt_analysis_identifies_overdue_and_collection_days() -> None:
    result = analyze_debt(
        [
            {"amount": 100, "paid_amount": 20, "invoice_date": "2026-01-01", "due_date": "2026-01-10", "paid_date": "2026-01-20"},
            {"amount": 50, "paid_amount": 0, "due_date": "2026-03-01"},
        ],
        cash_balance=100,
        reference_date="2026-02-01",
    )
    assert result["outstanding"] == 130
    assert result["overdue_amount"] == 80
    assert result["overdue_count"] == 1
    assert result["average_collection_days"] == 19


def test_break_even_and_validation() -> None:
    result = analyze_break_even(
        fixed_costs=1000,
        variable_cost_per_unit=10,
        sale_price_per_unit=20,
        planned_units=150,
        capacity_units=200,
    )
    assert result["break_even_units"] == 100
    assert result["operating_profit"] == 500
    assert result["capacity_utilization"] == 0.75
    with pytest.raises(ValueError, match="sale price"):
        analyze_break_even(fixed_costs=1, variable_cost_per_unit=10, sale_price_per_unit=10, planned_units=1, capacity_units=1)


def test_cash_flow_forecast_reports_shortfall() -> None:
    result = forecast_cash_flow(
        [{"date": "2026-01-01", "kind": "outflow", "amount": 100}, {"date": "2026-02-15", "kind": "outflow", "amount": 100}],
        starting_cash=50,
        as_of="2026-01-31",
        horizons=(30, 90),
    )
    assert result["projections"][0]["projected_cash"] < 0
    assert result["working_capital_need"] > 0
    assert result["projections"][0]["risk"] == "critical"


def test_sector_benchmark_and_early_warning() -> None:
    benchmark = benchmark_sectors([
        {"sector": "metal", "debt_ratio": 0.8, "net_margin": 0.04, "receivable_days": 90, "payable_days": 60, "capacity_utilization": 0.7},
        {"sector": "food", "debt_ratio": 0.4, "net_margin": 0.12, "receivable_days": 45, "payable_days": 40, "capacity_utilization": 0.8},
    ])
    assert benchmark["highest_debt_ratio"] == "metal"
    risk = assess_risk({"overdue_ratio": 0.6, "cash_to_short_term_due": 0.4, "cash_projections": [{"projected_cash": -1}], "starting_cash": 100, "break_even": {}, "debt_ratio": 0.8})
    assert risk["risk_level"] == "critical"
    assert len(risk["alerts"]) >= 3


def test_end_to_end_sample_report_contains_provenance_and_insights() -> None:
    sample = Path("data/simulated/sample_company.json")
    report = analyze_company(json.loads(sample.read_text(encoding="utf-8")))
    assert report["data_provenance"]["type"] == "simulated"
    assert report["early_warning"]["risk_level"] in {"low", "medium", "high", "critical"}
    assert len(report["ai_insights"]["top_three_risks"]) <= 3
    assert "disclaimer" in report["ai_insights"]
    assert build_insights(
        debt=report["debt_analysis"],
        break_even=report["break_even_analysis"],
        cash_flow=report["cash_flow_analysis"],
        risk=report["early_warning"],
    )["scenarios"]["base"]["cash_90d"] == report["ai_insights"]["scenarios"]["base"]["cash_90d"]
