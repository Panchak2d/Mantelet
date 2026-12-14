"""Protect the sampled photos with the warp arm at each budget and pick the equal footing budget.

    python scripts/run_bend_sweep.py --dataset-id facesynthetics \\
        --source data/dataset_100.zip --models-dir data/models

For every budget it records PSNR, SSIM and the face match beside the unprotected photo, then
applies the equal footing rule of the test plan to pick the budget for the red team run. It
makes no attack. Needs the ``ml`` extra, the model files and an approved dataset.
"""

import argparse
import csv
import json
import sys
import time
from pathlib import Path

from mantelet import baseline, bend, datasets, faces, metrics, sface_copy

ROOT = Path(__file__).resolve().parent.parent
BUDGETS = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)
TARGET_PSNR = 37.0
PSNR_WINDOW = 1.0
FLOOR_PSNR = 30.0
FLOOR_SSIM = 0.90
FIELDS = ("image", "budget", "psnr", "ssim", "similarity", "matched")


def pick_budget(summaries):
    """Apply the equal footing rule of the test plan to a list of per budget summaries.

    Each summary has ``budget``, ``mean_psnr``, ``worst_psnr`` and ``worst_ssim``. A budget is
    usable if every photo is at the PSNR and SSIM floors. Among usable budgets with a mean PSNR
    within 1 dB of 37, the one closest to 37 is picked. If there is none, the largest usable
    budget is picked and flagged as not at equal footing. If no budget is usable, nothing is.
    """
    usable = [
        s for s in summaries if s["worst_psnr"] >= FLOOR_PSNR and s["worst_ssim"] >= FLOOR_SSIM
    ]
    near = [s for s in usable if abs(s["mean_psnr"] - TARGET_PSNR) <= PSNR_WINDOW]
    if near:
        best = min(near, key=lambda s: abs(s["mean_psnr"] - TARGET_PSNR))
        return {"budget": best["budget"], "equal_footing": True}
    if usable:
        return {"budget": max(s["budget"] for s in usable), "equal_footing": False}
    return {"budget": None, "equal_footing": False}


def summarise(rows):
    summaries = []
    for budget in sorted({r["budget"] for r in rows}):
        group = [r for r in rows if r["budget"] == budget]
        psnrs = [r["psnr"] for r in group]
        matches = sum(1 for r in group if r["matched"])
        summaries.append(
            {
                "budget": budget,
                "photos": len(group),
                "mean_psnr": sum(psnrs) / len(psnrs),
                "worst_psnr": min(psnrs),
                "worst_ssim": min(r["ssim"] for r in group),
                "matches": matches,
            }
        )
    return summaries


def report(summaries, choice):
    lines = [
        "# Warp arm budget sweep",
        "",
        "Budget is the largest control point in pixels. A match is against the unprotected "
        "photo with no processing, so it shows the protection alone.",
        "",
        "| Budget | Photos | Mean PSNR | Worst PSNR | Worst SSIM | Face matches |",
        "|---|---|---|---|---|---|",
    ]
    for s in summaries:
        lines.append(
            f"| {s['budget']:g} | {s['photos']} | {s['mean_psnr']:.2f} | {s['worst_psnr']:.2f} "
            f"| {s['worst_ssim']:.3f} | {s['matches']} of {s['photos']} |"
        )
    if choice["budget"] is None:
        lines += ["", "No budget keeps every photo at 30 dB and SSIM 0.90, so no budget is picked."]
    else:
        footing = "at equal footing" if choice["equal_footing"] else "NOT at equal footing"
        lines += ["", f"Picked budget for the red team run: {choice['budget']:g} ({footing})."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dataset-id", required=True)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--budgets", type=float, nargs="+", default=list(BUDGETS))
    parser.add_argument("--models-dir", type=Path, default=ROOT / "data" / "models")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    try:
        entry = datasets.get_entry(args.dataset_id)
        datasets.require_approved(entry)
        face_model = faces.OpenCVFaceModel(args.models_dir)
        module = sface_copy.load_copy(args.models_dir)
    except (ValueError, faces.ModelFileError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    out = args.out or ROOT / "outputs" / f"bend-sweep-{entry.id}-seed{args.seed}"
    if not args.force and (out / "sweep.json").exists():
        print(f"Error: results already exist in '{out}'. Use --force", file=sys.stderr)
        return 1
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    try:
        with datasets.ImageSource(args.source, entry.skip_suffixes) as source:
            names = datasets.sample_names(source.names, args.count, args.seed)
            photos = []
            for name in names:
                original = source.load(name)
                reference = face_model.embed(original)
                if reference is not None:
                    photos.append((name, original, reference))
            print(f"{len(photos)} of {len(names)} photos have a face")
            for budget in args.budgets:
                started = time.time()
                protection = bend.bend_protection(f"bend-{budget:g}", module, face_model, budget)
                for index, (name, original, reference) in enumerate(photos):
                    seed = baseline.derive_seed(args.seed, index, 0)
                    protected = protection.apply(original, seed)
                    scores = metrics.compare(original, protected)
                    vector = face_model.embed(protected)
                    similarity = (
                        None if vector is None else faces.cosine_similarity(reference, vector)
                    )
                    rows.append(
                        {
                            "image": name, "budget": budget, "psnr": scores.psnr,
                            "ssim": scores.ssim, "similarity": similarity,
                            "matched": faces.same_person(similarity),
                        }
                    )
                print(f"budget {budget:g} done in {time.time() - started:.0f} s", flush=True)
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    summaries = summarise(rows)
    choice = pick_budget(summaries)
    with open(out / "sweep-rows.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    (out / "sweep.json").write_text(
        json.dumps({"summaries": summaries, "choice": choice}, indent=2), encoding="utf-8"
    )
    text = report(summaries, choice)
    (out / "report.md").write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
