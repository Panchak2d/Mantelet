"""Draw the baseline face match rates with their Wilson intervals as an SVG file.

One row per condition: a dot at the match rate and a line for the 95 percent Wilson interval.
No plotting library. The data are the ``matched`` column of the baseline ``records.csv``.
"""

from __future__ import annotations

import csv
from collections.abc import Sequence
from html import escape
from pathlib import Path

from mantelet import baseline

LEFT, RIGHT, TOP, BOTTOM, ROW = 190, 24, 52, 44, 28
WIDTH = 640
AXIS_MIN = 70.0
COLOUR, TEXT, GRID = "#1f5fa8", "#222222", "#d9d9d9"


def match_counts(path: str | Path) -> list[tuple[str, int, int]]:
    """(condition, matches, photos) in file order from a baseline ``records.csv``."""
    counts: dict[str, list[int]] = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["original_face_found"] != "True":
                continue
            entry = counts.setdefault(row["condition"], [0, 0])
            entry[0] += row["matched"] == "True"
            entry[1] += 1
    return [(name, hits, total) for name, (hits, total) in counts.items()]


def render_baseline_graph(rows: Sequence[tuple[str, int, int]], title: str) -> str:
    """The SVG text. Each row is (label, matches, photos). A lost face counts as no match."""
    if not rows or any(total < 1 or not 0 <= hits <= total for _, hits, total in rows):
        raise ValueError("every row needs 0 <= matches <= photos and at least one photo")
    height = TOP + ROW * len(rows) + BOTTOM
    span = WIDTH - LEFT - RIGHT

    def x(percent: float) -> float:
        return LEFT + (percent - AXIS_MIN) / (100 - AXIS_MIN) * span

    ticks = "".join(
        f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="{TOP - 8}" y2="{height - BOTTOM + 4}" '
        f'stroke="{GRID}"/><text x="{x(t):.1f}" y="{height - BOTTOM + 20}" text-anchor="middle" '
        f'font-family="sans-serif" font-size="11" fill="{TEXT}">{t}%</text>'
        for t in range(int(AXIS_MIN), 101, 10)
    )
    body = ""
    for index, (label, hits, total) in enumerate(rows):
        y = TOP + ROW * index + ROW / 2
        low, high = baseline.wilson_interval(hits, total)
        body += (
            f'<text x="{LEFT - 8}" y="{y + 4:.1f}" text-anchor="end" font-family="sans-serif" '
            f'font-size="12" fill="{TEXT}">{escape(label)}</text>'
            f'<line x1="{x(max(100 * low, AXIS_MIN)):.1f}" x2="{x(100 * high):.1f}" y1="{y}" '
            f'y2="{y}" stroke="{COLOUR}" stroke-width="2"/>'
            f'<circle cx="{x(max(100 * hits / total, AXIS_MIN)):.1f}" cy="{y}" r="4" '
            f'fill="{COLOUR}"/>'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="graph-title">'
        f'<title id="graph-title">{escape(title)}</title>'
        f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>{ticks}{body}'
        f'<text x="{LEFT}" y="24" font-family="sans-serif" font-size="14" font-weight="bold" '
        f'fill="{TEXT}">{escape(title)}</text></svg>\n'
    )
