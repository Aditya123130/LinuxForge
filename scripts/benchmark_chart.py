#!/usr/bin/env python3
"""Draw the verified recovery-downtime chart (README, REL-01) from the tracked Day 5 campaigns.

Usage: scripts/benchmark_chart.py [OUT.svg]   (default: docs/history/day7/benchmark_downtime.svg)

Reads only docs/evidence/benchmarks/*/campaign.json and summary.csv (3 warm-ups + 30 measured trials each,
this WSL2 host only, BM-10). One measure (downtime_ms = detection + restoration, BM-08) for the five fault
campaigns, on one logarithmic axis: median (dot), min-max (line), P95 (tick). Every mark has a <title>
tooltip. Execution overhead (BENCH-01) and report generation (BENCH-08) measure other things and stay in
the README table. Colours: the dataviz reference palette, slot 1 (light #257de0 / dark #338ced).
"""

from __future__ import annotations

import csv
import json
import math
import sys
from html import escape
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "evidence" / "benchmarks"


def load() -> list[dict[str, Any]]:
    rows = []
    for d in sorted(SRC.glob("2*")):
        c = json.loads((d / "campaign.json").read_text(encoding="utf-8"))
        summ = {r["metric"]: r for r in csv.DictReader((d / "summary.csv").open(encoding="utf-8"))}
        if "downtime_ms" not in summ or not c.get("qualifying"):
            continue
        s = summ["downtime_ms"]
        rows.append({
            "bench": c["bench_id"], "title": c["title"], "target": c["target"], "campaign": c["campaign_id"],
            "n": int(s["n"]), "median": float(s["median"]), "min": float(s["min"]), "max": float(s["max"]),
            "p95": float(s["p95"]), "poll": c.get("downtime_resolution_seconds"),
        })  # fmt: skip
    return sorted(rows, key=lambda r: r["median"])


def svg(rows: list[dict[str, Any]]) -> str:
    w, left, right, top, row_h = 900, 380, 40, 70, 46
    h = top + row_h * len(rows) + 70
    lo, hi = 0.1, 10000.0

    def x(v: float) -> float:
        return left + (math.log10(v) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * (w - left - right)

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
        'aria-labelledby="t d" font-family="system-ui, -apple-system, Segoe UI, sans-serif">',
        '<title id="t">LinuxForge recovery downtime per fault campaign (ms, log scale)</title>',
        '<desc id="d">Median, P95 and min-max of downtime (detection + restoration) over 30 measured trials '
        "per campaign, after 3 warm-ups; one WSL2 host, 2026-12-08.</desc>",
        "<style>",
        ".s{fill:#ffffff}.t1{fill:#191919}.t2{fill:#666666}.g{stroke:#e5e5e5}.a{stroke:#bdbdbd}"
        ".m{fill:#257de0}.r{stroke:#257de0}.ring{stroke:#ffffff}",
        "@media (prefers-color-scheme: dark){.s{fill:#191919}.t1{fill:#efefef}.t2{fill:#9c9c9c}"
        ".g{stroke:#333333}.a{stroke:#555555}.m{fill:#338ced}.r{stroke:#338ced}.ring{stroke:#191919}}",
        "</style>",
        f'<rect class="s" width="{w}" height="{h}" rx="8"/>',
        '<text class="t1" x="24" y="32" font-size="17" font-weight="600">Recovery downtime per fault campaign</text>',
        '<text class="t2" x="24" y="52" font-size="12.5">ms, log scale · dot = median, tick = P95, line = '
        "min-max · 30 measured trials each</text>",
    ]
    axis_y = top + row_h * len(rows) + 8
    for v in (0.1, 1, 10, 100, 1000, 10000):
        xv = x(v)
        out.append(f'<line class="g" x1="{xv:.1f}" y1="{top - 10}" x2="{xv:.1f}" y2="{axis_y}" stroke-width="1"/>')
        label = f"{v:g}"
        out.append(
            f'<text class="t2" x="{xv:.1f}" y="{axis_y + 18}" font-size="12" text-anchor="middle">{label}</text>'
        )
    out.append(f'<line class="a" x1="{left}" y1="{axis_y}" x2="{w - right}" y2="{axis_y}" stroke-width="1"/>')
    for i, r in enumerate(rows):
        cy = top + row_h * i + row_h / 2
        tip = escape(
            f"{r['bench']} {r['title']} ({r['target']}), campaign {r['campaign']}: median {r['median']:g} ms, "
            f"P95 {r['p95']:g} ms, min {r['min']:g} ms, max {r['max']:g} ms, n={r['n']}; "
            f"probe poll interval {r['poll']} s"
        )
        out.append(f"<g><title>{tip}</title>")
        out.append(f'<rect x="0" y="{cy - row_h / 2:.1f}" width="{w}" height="{row_h}" fill="transparent"/>')
        out.append(
            f'<text class="t1" x="24" y="{cy - 3:.1f}" font-size="13.5">{escape(str(r["bench"]))} '
            f"{escape(str(r['title']))}</text>"
        )
        out.append(
            f'<text class="t2" x="24" y="{cy + 14:.1f}" font-size="11.5">{escape(str(r["target"]))} · '
            f"median {r['median']:g} ms</text>"
        )
        x1, x2 = x(float(r["min"])), x(float(r["max"]))
        out.append(
            f'<line class="r" x1="{x1:.1f}" y1="{cy:.1f}" x2="{max(x2, x1 + 1):.1f}" y2="{cy:.1f}" '
            'stroke-width="2" stroke-linecap="round"/>'
        )
        xp = x(float(r["p95"]))
        out.append(
            f'<line class="r" x1="{xp:.1f}" y1="{cy - 7:.1f}" x2="{xp:.1f}" y2="{cy + 7:.1f}" stroke-width="2" '
            'stroke-linecap="round"/>'
        )
        xm = x(float(r["median"]))
        out.append(f'<circle class="m ring" cx="{xm:.1f}" cy="{cy:.1f}" r="5" stroke-width="2"/>')
        out.append("</g>")
    out.append(
        f'<text class="t2" x="24" y="{h - 14}" font-size="11">Downtime = detection + restoration (BM-08), '
        "bounded by the probe poll interval. This host only (BM-10). Data: docs/evidence/benchmarks/.</text>"
    )
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main(argv: list[str]) -> int:
    out = Path(argv[0]) if argv else ROOT / "docs" / "history" / "day7" / "benchmark_downtime.svg"
    rows = load()
    if not rows:
        print("no qualifying downtime campaigns found", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg(rows), encoding="utf-8")
    for r in rows:
        print(f"{r['bench']}: median {r['median']} P95 {r['p95']} min {r['min']} max {r['max']} n={r['n']}")
    print(f"wrote {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
