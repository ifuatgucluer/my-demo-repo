#!/usr/bin/env python3
"""SanayiEkonomiAI: explainable industrial financial intelligence MVP."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ai_engine.insights import build_insights
from modules.break_even.analyzer import analyze_break_even
from modules.cash_flow.forecast import forecast_cash_flow
from modules.debt_analysis.analyzer import analyze_debt
from modules.early_warning.risk import assess_risk
from modules.sector_analysis.benchmark import benchmark_sectors


def analyze_company(payload: dict[str, Any]) -> dict[str, Any]:
    """Analyze one company from the documented MVP JSON contract."""
    debt = analyze_debt(
        payload.get("obligations", []),
        cash_balance=float(payload.get("starting_cash", 0)),
        reference_date=payload.get("as_of"),
    )
    break_even = analyze_break_even(**payload["break_even"])
    cash_flow = forecast_cash_flow(
        payload.get("transactions", []),
        starting_cash=float(payload.get("starting_cash", 0)),
        as_of=payload["as_of"],
    )
    sector = benchmark_sectors(payload.get("sector_records", []))
    risk = assess_risk({
        **debt,
        "cash_projections": cash_flow["projections"],
        "starting_cash": cash_flow["starting_cash"],
        "break_even": break_even,
        "debt_ratio": payload.get("debt_ratio", 0),
    })
    return {
        "company": payload.get("company", {}),
        "data_provenance": payload.get("data_provenance", {"type": "simulated", "source": "user supplied", "as_of": payload["as_of"]}),
        "debt_analysis": debt,
        "break_even_analysis": break_even,
        "cash_flow_analysis": cash_flow,
        "sector_analysis": sector,
        "early_warning": risk,
        "ai_insights": build_insights(debt=debt, break_even=break_even, cash_flow=cash_flow, risk=risk),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Company analysis JSON input")
    parser.add_argument("--output", default="reports/industrial_financial_report.json")
    args = parser.parse_args()
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    report = analyze_company(payload)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"Saved report to: {output.resolve()}")


if __name__ == "__main__":
    main()
