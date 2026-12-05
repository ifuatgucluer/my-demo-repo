#!/usr/bin/env python3
"""AI-assisted next-month expense forecasting and budget optimization."""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
from typing import Any


def _month_index(month: str) -> tuple[int, int]:
    parts = month.split("-")
    if len(parts) != 2:
        raise ValueError("Months must use YYYY-MM format.")
    year, number = int(parts[0]), int(parts[1])
    if not 1 <= number <= 12:
        raise ValueError("Month must be between 01 and 12.")
    return year, number


def _next_month(month: str) -> str:
    year, number = _month_index(month)
    return f"{year + (number == 12):04d}-{1 if number == 12 else number + 1:02d}"


def forecast_next_month(
    report: dict[str, Any],
    *,
    monthly_income: float | None = None,
    savings_target: float = 0.1,
    history_months: int = 3,
    annual_inflation_rate: float = 0.0,
    seasonality_indices: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Forecast next-month categories with weighted trend and variability buffers.

    The model is intentionally transparent: recent months receive weights 1..n,
    and the recommended budget adds half a population standard deviation as a
    volatility buffer. Annual inflation is converted to a monthly compound
    factor, while an optional ``MM`` seasonality index adjusts the target month.
    Savings and optimization recommendations are separate from the raw forecast.
    """
    if not 0 <= savings_target < 1:
        raise ValueError("savings_target must be between 0 and 1")
    if history_months < 1:
        raise ValueError("history_months must be positive")
    if annual_inflation_rate <= -1:
        raise ValueError("annual_inflation_rate must be greater than -1")
    seasonality_indices = {f"{int(month):02d}": float(index) for month, index in (seasonality_indices or {}).items()}
    if any(not (1 <= int(month) <= 12) for month in seasonality_indices):
        raise ValueError("Seasonality keys must be month numbers from 01 to 12.")
    if any(float(index) <= 0 for index in seasonality_indices.values()):
        raise ValueError("Seasonality indices must be positive.")
    monthly = report.get("monthly_totals") or {}
    if not monthly:
        from visualize_expense_categories import monthly_category_totals

        monthly = monthly_category_totals(report)
    if not monthly:
        return {"forecast_month": None, "categories": {}, "recommendations": [], "method": "weighted-trend-volatility-buffer"}
    ordered_months = sorted(monthly, key=_month_index)
    selected = ordered_months[-history_months:]
    forecast_month = _next_month(ordered_months[-1])
    inflation_factor = (1 + annual_inflation_rate) ** (1 / 12)
    month_key = forecast_month[5:7]
    seasonality_index = float(seasonality_indices.get(month_key, 1.0))
    categories = sorted({category for month in selected for category in monthly[month]})
    results = {}
    for category in categories:
        values = [float(monthly[month].get(category, 0)) for month in selected]
        weights = list(range(1, len(values) + 1))
        weighted_average = sum(value * weight for value, weight in zip(values, weights)) / sum(weights)
        mean_value = sum(values) / len(values)
        deviation = math.sqrt(sum((value - mean_value) ** 2 for value in values) / len(values))
        trend = values[-1] - values[0] if len(values) > 1 else 0.0
        raw_forecast = max(0.0, weighted_average)
        forecast = raw_forecast * inflation_factor * seasonality_index
        recommended = max(0.0, forecast + 0.5 * deviation * inflation_factor * seasonality_index)
        results[category] = {
            "history": [round(value, 2) for value in values],
            "raw_forecast": round(raw_forecast, 2),
            "forecast": round(forecast, 2),
            "recommended_budget": round(recommended, 2),
            "volatility_buffer": round(0.5 * deviation, 2),
            "trend": "increasing" if trend > 0.05 * max(mean_value, 1) else "decreasing" if trend < -0.05 * max(mean_value, 1) else "stable",
        }
    total_forecast = sum(item["forecast"] for item in results.values())
    target_spend = monthly_income * (1 - savings_target) if monthly_income is not None else None
    recommendations = []
    rising = sorted((category for category, item in results.items() if item["trend"] == "increasing"), key=lambda c: results[c]["trend"], reverse=True)
    if rising:
        recommendations.append(f"Review rising categories before next month: {', '.join(rising[:3])}.")
    if target_spend is not None and total_forecast > target_spend:
        gap = total_forecast - target_spend
        recommendations.append(f"Reduce planned variable spending by at least {gap:.2f} to protect the savings target.")
    if not recommendations:
        recommendations.append("Keep category limits near the forecast and review actuals weekly.")
    return {
        "forecast_month": forecast_month,
        "history_months": selected,
        "categories": results,
        "total_forecast": round(total_forecast, 2),
        "monthly_income": round(monthly_income, 2) if monthly_income is not None else None,
        "savings_target": savings_target,
        "target_spend": round(target_spend, 2) if target_spend is not None else None,
        "annual_inflation_rate": annual_inflation_rate,
        "monthly_inflation_factor": round(inflation_factor, 6),
        "seasonality_index": round(seasonality_index, 6),
        "seasonality_month": month_key,
        "recommendations": recommendations,
        "method": "weighted-trend-volatility-buffer",
        "assumptions": ["Recent months are weighted more heavily than older months.", "Half a population standard deviation is used as a simple volatility buffer.", "The forecast is not a guaranteed future expense or personalized financial advice."],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True, help="Expense categorization report JSON")
    parser.add_argument("--output", default="reports/next_month_budget_forecast.json")
    parser.add_argument("--monthly-income", type=float)
    parser.add_argument("--savings-target", type=float, default=0.1)
    parser.add_argument("--history-months", type=int, default=3)
    parser.add_argument("--annual-inflation-rate", type=float, default=float(os.getenv("ANNUAL_INFLATION_RATE", "0")))
    parser.add_argument("--seasonality-indices", default=os.getenv("SEASONALITY_INDICES", "{}"), help='JSON such as {"04": 1.10, "12": 1.25}')
    args = parser.parse_args()
    report = json.loads(Path(args.report).read_text(encoding="utf-8"))
    seasonality = json.loads(args.seasonality_indices)
    result = forecast_next_month(
        report,
        monthly_income=args.monthly_income,
        savings_target=args.savings_target,
        history_months=args.history_months,
        annual_inflation_rate=args.annual_inflation_rate,
        seasonality_indices=seasonality,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
