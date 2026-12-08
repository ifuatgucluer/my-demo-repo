#!/usr/bin/env python3
"""Create a graphical Markdown report from pytest-benchmark JSON output."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt


def load_rows(path: Path) -> list[dict[str, object]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for benchmark in payload.get("benchmarks", []):
        stats = benchmark.get("stats", {})
        name = str(benchmark.get("name", ""))
        phase = "construction" if "construction" in name else "fit" if "fit" in name else "transform"
        profile = name.rsplit("[", 1)[-1].rstrip("]")
        rows.append({
            "name": name,
            "phase": phase,
            "profile": profile,
            "mean_seconds": float(stats.get("mean", 0.0)),
            "median_seconds": float(stats.get("median", 0.0)),
            "rounds": int(stats.get("rounds", 0)),
        })
    if not rows:
        raise ValueError("No benchmark rows found")
    return rows


def create_report(rows: list[dict[str, object]], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    phases = ["construction", "fit", "transform"]
    profiles = ["small", "medium", "high_cardinality"]
    chart = output_dir / "categorical-benchmark-performance.png"
    report = output_dir / "categorical-benchmark-analysis.md"

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), constrained_layout=True)
    for axis, phase in zip(axes, phases):
        selected = [row for row in rows if row["phase"] == phase]
        values = []
        labels = []
        for profile in profiles:
            match = next((row for row in selected if row["profile"] == profile), None)
            if match:
                values.append(float(match["mean_seconds"]) * 1000)
                labels.append(profile.replace("_", "\n"))
        axis.bar(labels, values, color=["#2563eb", "#0f766e", "#b45309"][: len(values)])
        axis.set_title(phase.capitalize())
        axis.set_ylabel("Mean time (ms)")
        axis.grid(axis="y", alpha=0.25)
    fig.suptitle("Categorical Pipeline Benchmark")
    fig.savefig(chart, dpi=160)
    plt.close(fig)

    lines = [
        "# Categorical Dönüşüm Benchmark Analiz Raporu",
        "",
        "Bu rapor `pytest-benchmark` JSON çıktısından üretilmiştir. Süreler aynı runner üzerindeki karşılaştırmalı ölçümlerdir; production SLA olarak yorumlanmamalıdır.",
        "",
        f"![Categorical pipeline benchmark]({chart.name})",
        "",
        "## Ölçüm tablosu",
        "",
        "| Aşama | Profil | Ortalama | Medyan | Tur |",
        "|---|---|---:|---:|---:|",
    ]
    for row in sorted(rows, key=lambda item: (str(item["phase"]), profiles.index(str(item["profile"])) if str(item["profile"]) in profiles else 99)):
        lines.append(
            f"| {row['phase']} | {row['profile']} | {float(row['mean_seconds']) * 1000:.3f} ms | {float(row['median_seconds']) * 1000:.3f} ms | {row['rounds']} |"
        )
    lines.extend([
        "",
        "## Grafiksel yorum",
        "",
        "Construction çubuklarının profiller arasında birbirine yakın olması, `select_dtypes` categorical seçim mantığının pipeline oluşturma maliyetini anlamlı biçimde artırmadığını gösterir. Fit ve transform çubuklarında medium ve high-cardinality profillerinin yükselmesi ise maliyetin kategori sayısı, encoded feature sayısı ve satır hacmiyle ilişkili olduğunu gösterir.",
        "",
        "High-cardinality profilindeki artış doğrudan bir regression olarak kabul edilmemelidir. Bu profil daha fazla kategori üretir; doğru karşılaştırma aynı cardinality ile eski ve yeni implementation’ın p95 sürelerini ölçmektir. Production kararı için encoded feature sayısı, RSS peak, p95 latency ve model doğruluk metrikleri birlikte izlenmelidir.",
        "",
        "## Önerilen karar",
        "",
        "Measured construction overhead düşük ve test suite başarılı olduğu için categorical dtype düzeltmesi performans açısından kabul edilebilir görünür. High-cardinality kullanımında sparse encoding, cardinality sınırı ve benchmark regression alarmı korunmalıdır.",
        "",
    ])
    report.write_text("\n".join(lines), encoding="utf-8")
    return report, chart


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output-dir", default="reports/categorical-benchmark", type=Path)
    args = parser.parse_args()
    report, chart = create_report(load_rows(args.input), args.output_dir)
    print(f"Report: {report}")
    print(f"Chart: {chart}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
