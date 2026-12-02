"""Break-even and production economics calculations."""
from __future__ import annotations

from typing import Any


def analyze_break_even(
    *,
    fixed_costs: float,
    variable_cost_per_unit: float,
    sale_price_per_unit: float,
    planned_units: float,
    capacity_units: float,
) -> dict[str, Any]:
    """Calculate break-even volume, profit, safety margin, and sensitivities."""
    values = [fixed_costs, variable_cost_per_unit, sale_price_per_unit, planned_units, capacity_units]
    if any(value < 0 for value in values):
        raise ValueError("Financial inputs cannot be negative.")
    if capacity_units <= 0 or sale_price_per_unit <= variable_cost_per_unit:
        raise ValueError("Capacity must be positive and sale price must exceed variable cost.")
    contribution = sale_price_per_unit - variable_cost_per_unit
    break_even_units = fixed_costs / contribution
    operating_profit = planned_units * contribution - fixed_costs
    margin_units = planned_units - break_even_units
    return {
        "fixed_costs": round(fixed_costs, 2),
        "variable_cost_per_unit": round(variable_cost_per_unit, 2),
        "sale_price_per_unit": round(sale_price_per_unit, 2),
        "contribution_margin_per_unit": round(contribution, 2),
        "contribution_margin_ratio": round(contribution / sale_price_per_unit, 6),
        "break_even_units": round(break_even_units, 2),
        "break_even_revenue": round(break_even_units * sale_price_per_unit, 2),
        "planned_units": round(planned_units, 2),
        "operating_profit": round(operating_profit, 2),
        "margin_of_safety_units": round(margin_units, 2),
        "margin_of_safety_ratio": round(margin_units / planned_units, 6) if planned_units else None,
        "capacity_utilization": round(planned_units / capacity_units, 6),
        "sensitivity": {
            "variable_cost_plus_10pct": round(fixed_costs / (sale_price_per_unit - variable_cost_per_unit * 1.1), 2)
            if sale_price_per_unit > variable_cost_per_unit * 1.1 else None,
            "sale_price_minus_10pct": round(fixed_costs / (sale_price_per_unit * 0.9 - variable_cost_per_unit), 2)
            if sale_price_per_unit * 0.9 > variable_cost_per_unit else None,
        },
    }
