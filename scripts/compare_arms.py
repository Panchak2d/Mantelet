"""Compare protection arms on both judged groups from finished red team folders.

    python scripts/compare_arms.py --manifest outputs/arms-manifest.json

The manifest is a JSON list with one entry per run: arm, seed, folder, protection,
equal_footing. The script runs nothing. It reads the folders and writes ``report.md`` and
``results.json`` next to the manifest, or into ``--out``.
"""

import argparse
import json
import sys
from pathlib import Path

from mantelet import arms


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    try:
        runs = arms.load_manifest(args.manifest)
        results = arms.judge_runs(runs)
    except (OSError, ValueError, KeyError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    verdict_rows = arms.verdicts(results)
    out = args.out or args.manifest.parent / "arms-comparison"
    out.mkdir(parents=True, exist_ok=True)
    text = arms.report(results, verdict_rows)
    (out / "report.md").write_text(text, encoding="utf-8")
    (out / "results.json").write_text(
        json.dumps({"results": results, "verdicts": verdict_rows}, indent=2), encoding="utf-8"
    )
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
