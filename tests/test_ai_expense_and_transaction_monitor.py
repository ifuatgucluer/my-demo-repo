from __future__ import annotations

import json
from pathlib import Path

import pytest

from ai_expense_categorizer import categorize_transactions
from daily_transaction_monitor import monitor_transactions
from visualize_expense_categories import create_monthly_category_chart, monthly_category_totals


def test_expense_categorizer_assigns_everyday_categories() -> None:
    report = categorize_transactions([
        {"description": "Migros market alışverişi", "amount": 120},
        {"description": "Netflix abonelik", "amount": 230},
        {"description": "Benzin yakıt", "amount": 800},
        {"description": "Doktor muayene ilaç", "amount": 450},
    ])
    categories = [item["predicted_category"] for item in report["transactions"]]
    assert categories == ["groceries", "subscriptions", "transport", "health"]
    assert report["category_totals"]["groceries"] == 120
    assert all(0 <= item["confidence"] <= 1 for item in report["transactions"])


def test_expense_categorizer_requires_descriptions_and_valid_threshold() -> None:
    with pytest.raises(ValueError, match="non-empty description"):
        categorize_transactions([{"description": "", "amount": 10}])
    with pytest.raises(ValueError, match="between 0 and 1"):
        categorize_transactions([], min_confidence=1.1)
    with pytest.raises(ValueError, match="cannot be negative"):
        categorize_transactions([{"description": "market", "amount": -1}])


def test_expense_categorizer_accepts_zero_amount_and_empty_input() -> None:
    assert categorize_transactions([])["category_totals"] == {}
    report = categorize_transactions([{"description": "market alışverişi", "amount": 0}])
    assert report["transactions"][0]["predicted_category"] == "groceries"
    assert report["category_totals"]["groceries"] == 0


def test_transaction_monitor_detects_recurring_payment_and_outlier() -> None:
    report = monitor_transactions([
        {"date": "2026-01-05", "merchant": "Netflix", "amount": 230},
        {"date": "2026-02-05", "merchant": "Netflix", "amount": 250},
        {"date": "2026-03-05", "merchant": "Netflix", "amount": 250},
        {"date": "2026-01-03", "merchant": "Market", "amount": 100},
        {"date": "2026-01-10", "merchant": "Market", "amount": 110},
        {"date": "2026-01-17", "merchant": "Market", "amount": 1000},
    ])
    assert report["transactions_analyzed"] == 6
    assert any(item["merchant"] == "netflix" for item in report["recurring_payments"])
    assert any(item["merchant"] == "market" for item in report["amount_anomalies"])


def test_transaction_monitor_rejects_invalid_inputs_and_supports_empty_data() -> None:
    assert monitor_transactions([])["anomaly_count"] == 0
    with pytest.raises(ValueError, match="positive"):
        monitor_transactions([], z_threshold=0)
    with pytest.raises(ValueError, match="requires date and merchant"):
        monitor_transactions([{"amount": 10}])
    with pytest.raises(ValueError, match="cannot be negative"):
        monitor_transactions([{"date": "2026-01-01", "merchant": "x", "amount": -1}])


def test_daily_transaction_sample_is_json_compatible() -> None:
    transactions = json.loads(Path("data/simulated/daily_transactions_sample.json").read_text(encoding="utf-8"))
    categories = categorize_transactions(transactions)
    monitoring = monitor_transactions(transactions)
    assert categories["transactions"]
    assert monitoring["merchant_count"] == 3
    json.dumps({"categories": categories, "monitoring": monitoring})


def test_monthly_category_totals_and_chart(tmp_path: Path) -> None:
    report_path = tmp_path / "categories.json"
    chart_path = tmp_path / "charts" / "monthly.png"
    report_path.write_text(json.dumps({
        "transactions": [
            {"date": "2026-01-02", "amount": 100, "predicted_category": "groceries"},
            {"date": "2026-01-20", "amount": 0, "predicted_category": "transport"},
            {"date": "2026-02-02", "amount": 250, "predicted_category": "subscriptions"},
        ]
    }), encoding="utf-8")
    monthly = monthly_category_totals(json.loads(report_path.read_text(encoding="utf-8")))
    assert monthly == {"2026-01": {"groceries": 100.0, "transport": 0.0}, "2026-02": {"subscriptions": 250.0}}
    assert create_monthly_category_chart(report_path, chart_path) == monthly
    assert chart_path.exists() and chart_path.stat().st_size > 0


def test_monthly_visualization_rejects_missing_dates(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="ISO date"):
        monthly_category_totals({"transactions": [{"amount": 10, "predicted_category": "other"}]})
