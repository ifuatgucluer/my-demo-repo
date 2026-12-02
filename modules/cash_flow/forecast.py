"""Cash-flow projection with explicit assumptions and scheduled transactions."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Iterable


def _transaction_date(value: Any) -> date:
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def forecast_cash_flow(
    transactions: Iterable[dict[str, Any]],
    *,
    starting_cash: float,
    as_of: str | date,
    horizons: tuple[int, ...] = (30, 60, 90, 180),
) -> dict[str, Any]:
    """Project cash using historical average net flow plus scheduled future items.

    Transactions use ``date``, ``kind`` (``inflow`` or ``outflow``), and
    positive ``amount``. Historical average is calculated from the observed
    calendar span, while future dated transactions are added explicitly.
    """
    reference = _transaction_date(as_of)
    rows = list(transactions)
    if starting_cash < 0 or any(float(row["amount"]) < 0 for row in rows):
        raise ValueError("Cash and transaction amounts cannot be negative.")
    if any(row.get("kind") not in {"inflow", "outflow"} for row in rows):
        raise ValueError("Transaction kind must be inflow or outflow.")
    historical = [row for row in rows if _transaction_date(row["date"]) <= reference]
    if historical:
        first = min(_transaction_date(row["date"]) for row in historical)
        span_days = max(1, (reference - first).days + 1)
        historical_net = sum((1 if row["kind"] == "inflow" else -1) * float(row["amount"]) for row in historical)
        average_daily_net = historical_net / span_days
    else:
        average_daily_net = 0.0
    projections = []
    for horizon in horizons:
        if horizon <= 0:
            raise ValueError("Forecast horizons must be positive.")
        end = reference + timedelta(days=horizon)
        scheduled_net = sum(
            (1 if row["kind"] == "inflow" else -1) * float(row["amount"])
            for row in rows
            if reference < _transaction_date(row["date"]) <= end
        )
        projected_cash = starting_cash + average_daily_net * horizon + scheduled_net
        projections.append({
            "days": horizon,
            "scheduled_net": round(scheduled_net, 2),
            "projected_cash": round(projected_cash, 2),
            "cash_shortfall": round(max(0.0, -projected_cash), 2),
            "risk": "critical" if projected_cash < 0 else "watch" if projected_cash < starting_cash * 0.25 else "stable",
        })
    minimum_cash = min((item["projected_cash"] for item in projections), default=starting_cash)
    return {
        "as_of": reference.isoformat(),
        "starting_cash": round(starting_cash, 2),
        "historical_average_daily_net": round(average_daily_net, 2),
        "working_capital_need": round(max(0.0, -minimum_cash), 2),
        "projections": projections,
        "assumptions": [
            "Historical average daily net flow continues through the forecast horizon.",
            "Future-dated transactions are included once and are not independently validated against bank records.",
        ],
    }
