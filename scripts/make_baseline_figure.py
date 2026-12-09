"""Draw the baseline match rates with Wilson intervals for docs/research/results.md.

python scripts/make_baseline_figure.py outputs/baseline-facesynthetics-seed0/records.csv
"""

import sys
from pathlib import Path

from mantelet import baselinegraph

OUTPUT = (
    Path(__file__).resolve().parent.parent / "docs" / "research" / "figures" / "baseline-match.svg"
)
TITLE = "Baseline face match rate by condition, 95% Wilson interval"


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("Usage: make_baseline_figure.py RECORDS_CSV", file=sys.stderr)
        return 1
    try:
        rows = baselinegraph.match_counts(args[0])
        OUTPUT.write_text(baselinegraph.render_baseline_graph(rows, TITLE), encoding="utf-8")
    except (OSError, ValueError, KeyError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(f"Wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
