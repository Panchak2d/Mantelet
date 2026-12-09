"""Compare protection arms on the two judged attacker groups, with the pass rule of the test plan.

Reads the folders written by ``scripts/run_redteam.py`` (``records.csv`` and ``pipeline.csv``)
and applies the rule fixed in Experiments A and B and Amendments 1 and 2. It runs nothing and
changes no number. The pass rule per group is a drop of at least 50 points, a mean survival of
at least 0.5 at the centre crop, and every photo at the quality floor. An arm counts as better
than ``single`` only if it is at equal footing and its drop on seed 0 is higher by 15 points on
the same group.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from mantelet import baseline, faces

FIRST_GROUP = ("non-local-means", "noise-then-non-local-means", "noise-then-jpeg", "blur-then-jpeg")
SECOND_GROUP = (*FIRST_GROUP, "rebend", "align5")
GROUPS = {"first": FIRST_GROUP, "second": SECOND_GROUP}
REQUIRED_GROUP = {"bend": "second"}
BASELINE_ARM = "single"
UNBUILT = ("low-mid", "stack", "channel", "dist")
SEEDS = (0, 1, 2)
MIN_DROP = 50.0
MIN_SURVIVAL = 0.5
BETTER_MARGIN = 15.0
STRICT_THRESHOLD = 0.45


def _float(text: str) -> float | None:
    return float(text) if text not in ("", None) else None


def read_run(folder: str | Path) -> tuple[list[dict], list[dict]]:
    """The attack records and the pipeline rows of one red team folder."""
    folder = Path(folder)
    with open(folder / "records.csv", newline="", encoding="utf-8") as handle:
        records = list(csv.DictReader(handle))
    with open(folder / "pipeline.csv", newline="", encoding="utf-8") as handle:
        pipeline = list(csv.DictReader(handle))
    return records, pipeline


def judge_group(
    records: list[dict],
    pipeline: list[dict],
    protection: str,
    group: str,
    threshold: float = faces.COSINE_MATCH_THRESHOLD,
) -> dict:
    """Judge one protection on one group. ``threshold`` other than the gate's is secondary only."""
    rows = [r for r in records if r["protection"] == protection]
    controls = {r["image"]: r for r in rows if r["attack"] == "identity"}
    missing = sorted(set(GROUPS[group]) - {r["attack"] for r in rows})
    if not controls or missing:
        return {"group": group, "ran": False, "missing": missing}
    unprotected = {
        r["image"]: _float(r["similarity"]) for r in pipeline if r["protection"] == "none"
    }
    centre = {r["image"]: _float(r["centre"]) for r in pipeline if r["protection"] == protection}
    below_floor = sorted(n for n, r in controls.items() if r["admissible"] != "True")
    counted = sorted(
        n
        for n, r in controls.items()
        if r["admissible"] == "True"
        and r["original_face_found"] == "True"
        and (unprotected.get(n) or 0.0) >= threshold
    )
    wins = 0
    for name in counted:
        for row in rows:
            if row["image"] != name or row["attack"] not in GROUPS[group]:
                continue
            if row["admissible"] != "True":
                continue
            similarity = _float(row["similarity"])
            if similarity is None or similarity >= threshold:
                wins += 1
                break
    survival = [centre[n] for n in counted if centre.get(n) is not None]
    interval = baseline.wilson_interval(wins, len(counted)) if counted else None
    drop = 100.0 - 100.0 * wins / len(counted) if counted else None
    mean_survival = sum(survival) / len(survival) if survival else None
    passes = (
        bool(counted)
        and not below_floor
        and drop >= MIN_DROP
        and mean_survival is not None
        and mean_survival >= MIN_SURVIVAL
    )
    return {
        "group": group,
        "ran": True,
        "counted": len(counted),
        "below_floor": below_floor,
        "wins": wins,
        "drop": drop,
        "drop_interval": None
        if interval is None
        else (100 - 100 * interval[1], 100 - 100 * interval[0]),
        "mean_survival": mean_survival,
        "passes": passes,
    }


def judge_runs(runs: list[dict]) -> list[dict]:
    """One result per run and group. A run has arm, seed, folder, protection and equal_footing."""
    results = []
    for run in runs:
        records, pipeline = read_run(run["folder"])
        for group in GROUPS:
            gate = judge_group(records, pipeline, run["protection"], group)
            strict = judge_group(records, pipeline, run["protection"], group, STRICT_THRESHOLD)
            results.append(
                {
                    "arm": run["arm"],
                    "seed": run["seed"],
                    "equal_footing": run["equal_footing"],
                    "protection": run["protection"],
                    **gate,
                    "strict_drop": strict.get("drop"),
                }
            )
    return results


def verdicts(results: list[dict]) -> list[dict]:
    """One verdict per arm: judged result, replication, and comparison with ``single``."""
    by_key = {(r["arm"], r["seed"], r["group"]): r for r in results}
    out = []
    for arm in sorted({r["arm"] for r in results}):
        group = REQUIRED_GROUP.get(arm, "first")
        judged = by_key.get((arm, 0, group))
        if judged is None or not judged["ran"]:
            out.append({"arm": arm, "group": group, "state": "seed 0 not judged"})
            continue
        replicas = [by_key.get((arm, seed, group)) for seed in SEEDS[1:]]
        if not judged["passes"]:
            replication = "not applicable"
        elif any(r is None or not r["ran"] for r in replicas):
            replication = "replicas not run"
        else:
            replication = "replicated" if all(r["passes"] for r in replicas) else "not replicated"
        single = by_key.get((BASELINE_ARM, 0, group))
        better = None
        if arm != BASELINE_ARM and single is not None and single["ran"]:
            better = (
                judged["equal_footing"]
                and judged["passes"]
                and judged["drop"] - single["drop"] >= BETTER_MARGIN
            )
        out.append(
            {
                "arm": arm,
                "group": group,
                "state": "pass" if judged["passes"] else "no pass",
                "drop": judged["drop"],
                "replication": replication,
                "better_than_single": better,
                "equal_footing": judged["equal_footing"],
            }
        )
    return out


def _number(value: float | None, digits: int = 1) -> str:
    return "-" if value is None else f"{value:.{digits}f}"


def report(results: list[dict], verdict_rows: list[dict]) -> str:
    """The comparison as markdown."""
    lines = [
        "# Arms comparison",
        "",
        "Drop is 100 points minus the attacker win rate on the counted photos. The gate threshold "
        "is 0.363. The strict column uses 0.45 and is secondary: no gate uses it. A group that "
        "was not run says which attackers are missing.",
        "",
        "| Arm | Seed | Group | Counted | Below floor | Drop | 95% interval | Strict drop | "
        "Mean survival | Pass |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in sorted(results, key=lambda r: (r["arm"], r["seed"], r["group"])):
        if not r["ran"]:
            note = ", ".join(r["missing"]) or "no records"
            head = f"| {r['arm']} | {r['seed']} | {r['group']}"
            lines.append(f"{head} | not run: {note} | | | | | | |")
            continue
        interval = r["drop_interval"]
        span = "-" if interval is None else f"{interval[0]:.1f} to {interval[1]:.1f}"
        lines.append(
            f"| {r['arm']} | {r['seed']} | {r['group']} | {r['counted']} | {len(r['below_floor'])} "
            f"| {_number(r['drop'])} | {span} | {_number(r['strict_drop'])} "
            f"| {_number(r['mean_survival'], 3)} | {'yes' if r['passes'] else 'no'} |"
        )
    lines += [
        "",
        "## Verdicts",
        "",
        "| Arm | Judged group | Seed 0 | Drop | Replication | Better than single |",
        "|---|---|---|---|---|---|",
    ]
    for v in verdict_rows:
        better = v.get("better_than_single")
        if better is None:
            better_text = "-"
        elif better:
            better_text = "yes"
        else:
            better_text = "no (not at equal footing)" if not v["equal_footing"] else "no"
        lines.append(
            f"| {v['arm']} | {v['group']} | {v['state']} | {_number(v.get('drop'))} "
            f"| {v.get('replication', '-')} | {better_text} |"
        )
    built = {v["arm"] for v in verdict_rows}
    lines += ["", "Arms not built: " + ", ".join(a for a in UNBUILT if a not in built) + "."]
    return "\n".join(lines) + "\n"


def load_manifest(path: str | Path) -> list[dict]:
    """A JSON list of runs: arm, seed, folder, protection, equal_footing."""
    runs = json.loads(Path(path).read_text(encoding="utf-8"))
    for run in runs:
        missing = {"arm", "seed", "folder", "protection", "equal_footing"} - run.keys()
        if missing:
            raise ValueError(f"run {run!r} lacks {sorted(missing)}")
    return runs
