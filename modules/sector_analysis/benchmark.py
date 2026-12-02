"""Descriptive sector benchmarking for simulated or public aggregate data."""
from __future__ import annotations

from collections import defaultdict
from statistics import mean
from typing import Any, Iterable

METRICS = ("debt_ratio", "net_margin", "receivable_days", "payable_days", "capacity_utilization")


def benchmark_sectors(records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate sector metrics without implying causal or official rankings."""
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        sector = str(record.get("sector", "Unknown"))
        grouped[sector].append(record)
    sectors = {}
    for sector, rows in sorted(grouped.items()):
        metrics = {
            metric: round(mean(float(row[metric]) for row in rows), 6)
            for metric in METRICS
            if all(metric in row for row in rows)
        }
        sectors[sector] = {"companies": len(rows), "averages": metrics}
    ranked = sorted(
        sectors,
        key=lambda sector: (sectors[sector]["averages"].get("debt_ratio", 0), -sectors[sector]["averages"].get("net_margin", 0)),
        reverse=True,
    )
    return {
        "sectors": sectors,
        "highest_debt_ratio": ranked[0] if ranked else None,
        "methodology": "Unweighted arithmetic means over supplied records; data source and period must be tracked by the caller.",
    }
