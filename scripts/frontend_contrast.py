"""WCAG 2.2 contrast ratios for the LinuxForge report palette (docs/frontend/DESIGN_SYSTEM.md §3).

Reads the colour tokens from linuxforge.evidence.theme (the single source used by the reports) and prints the
ratio of every text/background pair the pages use. Exit 1 if any text pair is below 4.5:1 (AA, normal text) or
any non-text pair (rules that carry meaning, the focus ring) is below 3:1.

    .venv/bin/python scripts/frontend_contrast.py
"""

from __future__ import annotations

import sys

from linuxforge.evidence.theme import CONTRAST_PAIRS


def _lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_colour: str) -> float:
    h = hex_colour.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def ratio(fg: str, bg: str) -> float:
    a, b = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def main() -> int:
    bad = 0
    for name, fg, bg, kind in CONTRAST_PAIRS:
        need = 4.5 if kind == "text" else 3.0
        r = ratio(fg, bg)
        ok = r >= need
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {r:5.2f}:1 (needs {need}) {kind:8} {name}: {fg} on {bg}")
    print(f"{len(CONTRAST_PAIRS)} pairs, {bad} below the WCAG 2.2 AA threshold")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
