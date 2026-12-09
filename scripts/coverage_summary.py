#!/usr/bin/env python3
"""Summarise a coverage.py JSON report: line and branch coverage reported separately, per module.

Usage: scripts/coverage_summary.py COVERAGE.json [--critical]
coverage.py's own "Cover" column combines lines and branches; this script never does.
"""

from __future__ import annotations

import json
import sys

# Modules held to the >= 95 % line target (safety, validation, subprocess/timeout, cleanup/ownership,
# evidence verification, recovery).
CRITICAL = (
    "safety/guards.py",
    "safety/storage.py",
    "core/schema.py",
    "core/yamlsafe.py",
    "core/registry.py",
    "core/executor.py",
    "core/workspace.py",
    "backends/docker.py",
    "evidence/verify.py",
    "evidence/writer.py",
    "core/recovery.py",
)


def pct(a: int, b: int) -> float:
    return 100.0 * a / b if b else 100.0


def main(argv: list[str]) -> int:
    if not argv or argv[0].startswith("-"):
        print(__doc__, file=sys.stderr)
        return 2
    data = json.load(open(argv[0], encoding="utf-8"))
    t = data["totals"]
    print(
        f"TOTAL line {t['covered_lines']}/{t['num_statements']} = {pct(t['covered_lines'], t['num_statements']):.2f}%  "
        f"branch {t['covered_branches']}/{t['num_branches']} = {pct(t['covered_branches'], t['num_branches']):.2f}%"
    )
    rows = []
    for name, f in data["files"].items():
        s = f["summary"]
        short = name.split("linuxforge/", 1)[-1]
        rows.append((short, s["num_statements"], s["covered_lines"], s["num_branches"], s["covered_branches"]))
    only_critical = "--critical" in argv
    print(f"{'module':34} {'line':>8} {'branch':>8}  missed lines/branches")
    for short, ns, cl, nb, cb in sorted(rows, key=lambda r: pct(r[2], r[1])):
        if only_critical and short not in CRITICAL:
            continue
        flag = "  <95" if short in CRITICAL and pct(cl, ns) < 95 else ""
        print(f"{short:34} {pct(cl, ns):7.1f}% {pct(cb, nb):7.1f}%  {ns - cl}/{nb - cb}{flag}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
