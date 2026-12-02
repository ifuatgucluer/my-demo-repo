"""Debt, receivables, and payment-delay analytics for industrial firms."""
from __future__ import annotations

from datetime import date, datetime
from statistics import mean
from typing import Any, Iterable


def _as_date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def analyze_debt(
    obligations: Iterable[dict[str, Any]],
    *,
    cash_balance: float = 0.0,
    reference_date: str | date | None = None,
) -> dict[str, Any]:
    """Return transparent debt, overdue, and liquidity indicators.

    Each obligation needs ``amount`` and ``due_date``. ``paid_amount`` defaults
    to zero; ``paid_date`` is optional and is used for collection-delay days.
    """
    rows = list(obligations)
    as_of = _as_date(reference_date or date.today())
    total_due = sum(float(row["amount"]) for row in rows)
    total_paid = sum(float(row.get("paid_amount", 0.0)) for row in rows)
    outstanding = max(0.0, total_due - total_paid)
    overdue_rows = [
        row for row in rows
        if _as_date(row["due_date"]) < as_of and float(row.get("paid_amount", 0.0)) < float(row["amount"])
    ]
    overdue_amount = sum(
        max(0.0, float(row["amount"]) - float(row.get("paid_amount", 0.0)))
        for row in overdue_rows
    )
    collection_days = []
    for row in rows:
        if row.get("paid_date") and row.get("invoice_date"):
            collection_days.append((_as_date(row["paid_date"]) - _as_date(row["invoice_date"])).days)
    short_term_due = sum(
        max(0.0, float(row["amount"]) - float(row.get("paid_amount", 0.0)))
        for row in rows
        if (_as_date(row["due_date"]) - as_of).days <= 90
    )
    return {
        "as_of": as_of.isoformat(),
        "total_due": round(total_due, 2),
        "total_paid": round(total_paid, 2),
        "outstanding": round(outstanding, 2),
        "overdue_amount": round(overdue_amount, 2),
        "overdue_count": len(overdue_rows),
        "overdue_ratio": round(overdue_amount / outstanding, 6) if outstanding else 0.0,
        "average_collection_days": round(mean(collection_days), 2) if collection_days else None,
        "short_term_due_90d": round(short_term_due, 2),
        "cash_to_short_term_due": round(cash_balance / short_term_due, 6) if short_term_due else None,
    }
