from __future__ import annotations

import json
from email import policy
from email.parser import BytesParser
from pathlib import Path

import pytest

from ai_monthly_budget_forecast import forecast_next_month
from daily_transaction_monitor import monitor_transactions
from send_monthly_expense_email import build_message


def _report() -> dict:
    return {
        "monthly_totals": {
            "2026-01": {"groceries": 1000, "subscriptions": 200, "transport": 400},
            "2026-02": {"groceries": 1200, "subscriptions": 200, "transport": 500},
            "2026-03": {"groceries": 1500, "subscriptions": 250, "transport": 450},
        }
    }


def test_forecast_uses_recent_months_and_emits_optimization() -> None:
    result = forecast_next_month(_report(), monthly_income=3000, savings_target=0.1)
    assert result["forecast_month"] == "2026-04"
    assert result["history_months"] == ["2026-01", "2026-02", "2026-03"]
    assert result["categories"]["groceries"]["forecast"] > 1200
    assert result["categories"]["groceries"]["trend"] == "increasing"
    assert result["target_spend"] == 2700
    assert result["recommendations"]


def test_forecast_applies_inflation_and_next_month_seasonality() -> None:
    baseline = forecast_next_month(_report(), history_months=1)
    adjusted = forecast_next_month(
        _report(),
        history_months=1,
        annual_inflation_rate=0.12,
        seasonality_indices={"04": 1.25},
    )
    assert adjusted["forecast_month"] == "2026-04"
    assert adjusted["monthly_inflation_factor"] > 1
    assert adjusted["seasonality_index"] == 1.25
    assert adjusted["categories"]["groceries"]["raw_forecast"] == baseline["categories"]["groceries"]["raw_forecast"]
    assert adjusted["categories"]["groceries"]["forecast"] > baseline["categories"]["groceries"]["forecast"]


def test_forecast_supports_transaction_report_and_empty_report() -> None:
    transaction_report = {
        "transactions": [
            {"date": "2026-01-10", "amount": 100, "predicted_category": "food"},
            {"date": "2026-02-10", "amount": 200, "predicted_category": "food"},
        ]
    }
    result = forecast_next_month(transaction_report, history_months=1)
    assert result["forecast_month"] == "2026-03"
    assert result["categories"]["food"]["forecast"] == 200
    assert forecast_next_month({})["categories"] == {}


def test_forecast_rejects_invalid_parameters() -> None:
    with pytest.raises(ValueError, match="savings_target"):
        forecast_next_month(_report(), savings_target=1)
    with pytest.raises(ValueError, match="history_months"):
        forecast_next_month(_report(), history_months=0)
    with pytest.raises(ValueError, match="YYYY-MM"):
        forecast_next_month({"monthly_totals": {"March": {"food": 1}}})
    with pytest.raises(ValueError, match="greater than -1"):
        forecast_next_month(_report(), annual_inflation_rate=-1)
    with pytest.raises(ValueError, match="positive"):
        forecast_next_month(_report(), seasonality_indices={"04": 0})


def test_email_message_has_expected_attachments(tmp_path: Path) -> None:
    report = tmp_path / "report.json"
    chart = tmp_path / "chart.png"
    monitor = tmp_path / "transaction_monitor.json"
    report.write_text(json.dumps({"ok": True}), encoding="utf-8")
    chart.write_bytes(b"fake-png")
    monitor.write_text(json.dumps({"anomaly_count": 0}), encoding="utf-8")
    message = build_message(
        sender="reports@example.com",
        recipient="owner@example.com",
        subject="Monthly report",
        body="Review attached reports.",
        attachments=[report, chart, monitor],
    )
    parsed = BytesParser(policy=policy.default).parsebytes(message.as_bytes())
    assert parsed["Subject"] == "Monthly report"
    assert parsed["To"] == "owner@example.com"
    assert len(list(parsed.iter_attachments())) == 3


def test_transaction_monitor_emits_anomaly_and_recurring_sections() -> None:
    result = monitor_transactions(
        [
            {"date": "2026-01-05", "merchant": "Service", "amount": 100},
            {"date": "2026-02-05", "merchant": "Service", "amount": 110},
            {"date": "2026-03-05", "merchant": "Service", "amount": 500},
        ]
    )
    assert result["transactions_analyzed"] == 3
    assert "recurring_payments" in result
    assert "amount_anomalies" in result
    assert result["anomaly_count"] >= 1


def test_cron_template_contains_lock_and_first_day_schedule() -> None:
    cron = Path("cron/monthly_expense_report.cron").read_text(encoding="utf-8")
    assert "0 8 1 * *" in cron
    assert "flock" in cron
    assert "ANNUAL_INFLATION_RATE" in cron
    assert "SEASONALITY_INDICES" in cron
    assert "send_monthly_expense_email.py" in cron


def test_weekly_cron_template_contains_monday_schedule_and_isolation() -> None:
    cron = Path("cron/weekly_expense_report.cron").read_text(encoding="utf-8")
    assert "0 8 * * 1" in cron
    assert "weekly-expense-report.lock" in cron
    assert "reports/weekly" in cron
    assert "daily_transaction_monitor.py" in cron
    assert "transaction_monitor.json" in cron
    assert "--attachment reports/weekly/transaction_monitor.json" in cron
    assert '--subject \"Weekly expense report\"' in cron
    assert "send_monthly_expense_email.py" in cron
