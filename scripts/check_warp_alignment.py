"""Check whether the five-landmark alignment of the face match undoes a smooth warp.

    python scripts/check_warp_alignment.py --dataset-id facesynthetics \\
        --source data/dataset_100.zip

Every photo is warped two ways at several sizes: a random bending flow, and a
random shift, turn and zoom. The face model finds the face again, aligns it on its
own five landmarks and gives a face vector. The script records how well that vector
matches the vector of the unwarped photo, and how much of the landmark movement a
similarity transform cannot undo. No protection is involved: the warps are random.
It needs OpenCV and the face model files, not PyTorch.
"""

import argparse
import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from mantelet import baseline, datasets, faces, metrics, warp

ROOT = Path(__file__).resolve().parent.parent
MAX_PIXELS = (0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0)
KINDS = ("bend", "similarity")
GRID = 6
SURVIVAL_GRIDS = (3, 4, 6, 8, 12)
SURVIVAL_FLOWS = 5
SURVIVAL_PEAK = 8.0
FIELDS = (
    "image", "kind", "max_pixels", "psnr", "ssim", "face_found", "similarity", "matched",
    "landmark_residual",
)


def run(names, load, embedder, seed, first=0, last=None):
    rows = []
    for index, name in enumerate(names):
        if index < first or (last is not None and index >= last):
            continue
        original = load(name)
        reference = embedder.embed(original)
        points = embedder.landmarks(original)
        if reference is None or points is None:
            continue
        for kind_index, kind in enumerate(KINDS):
            for size_index, size in enumerate(MAX_PIXELS):
                condition = kind_index * len(MAX_PIXELS) + size_index
                flow_seed = baseline.derive_seed(seed, index, condition)
                height, width = original.height, original.width
                if kind == "bend":
                    flow = warp.smooth_flow(height, width, GRID, size, flow_seed)
                else:
                    flow = warp.similarity_flow(height, width, size, flow_seed)
                warped = warp.apply_flow(original, flow)
                scores = metrics.compare(original, warped)
                vector = embedder.embed(warped)
                moved = embedder.landmarks(warped)
                similarity = None if vector is None else faces.cosine_similarity(reference, vector)
                residual = None if moved is None else warp.similarity_residual(moved, points)
                rows.append(
                    {
                        "image": name, "kind": kind, "max_pixels": size,
                        "psnr": scores.psnr, "ssim": scores.ssim,
                        "face_found": vector is not None, "similarity": similarity,
                        "matched": faces.same_person(similarity), "landmark_residual": residual,
                    }
                )
    return rows


def alignment_survival(names, load, embedder, seed):
    """How much of a random bend is left inside the face crop after a five landmark alignment.

    For every photo and every control grid size, bends are drawn and the root mean square
    displacement is measured at 13 by 13 points of the 112 by 112 crop, mapped back to the
    photo, before and after the alignment undoes the best similarity of the landmarks. The
    ratio is the share left. It needs the landmarks only, so it has no detector noise.
    """
    crop = np.linspace(8, 104, 13)
    crop_points = np.stack(np.meshgrid(crop, crop), axis=-1).reshape(-1, 2)
    ratios = {grid: [] for grid in SURVIVAL_GRIDS}
    similarity_left = []
    for index, name in enumerate(names):
        image = load(name)
        landmarks = embedder.landmarks(image)
        if landmarks is None:
            continue
        matrix = warp.fit_similarity(landmarks, warp.ALIGN_TARGETS)
        points = (crop_points - matrix[:, 2]) @ np.linalg.inv(matrix[:, :2]).T
        inside = (points >= 0).all(axis=1) & (points <= image.width - 1).all(axis=1)
        for grid_index, grid in enumerate(SURVIVAL_GRIDS):
            for draw in range(SURVIVAL_FLOWS):
                flow_seed = baseline.derive_seed(seed, index, 100 + grid_index * 10 + draw)
                flow = warp.smooth_flow(image.height, image.width, grid, SURVIVAL_PEAK, flow_seed)
                before, after = warp.displacement_after_alignment(flow, landmarks, points[inside])
                ratios[grid].append(after / before)
        flow = warp.similarity_flow(image.height, image.width, SURVIVAL_PEAK, seed)
        _, left = warp.displacement_after_alignment(flow, landmarks, points[inside])
        similarity_left.append(left)
    lines = [
        "| Control grid | Flows | Mean share of displacement left | 10th to 90th percentile |",
        "|---|---|---|---|",
    ]
    for grid, values in ratios.items():
        low, high = np.quantile(values, [0.1, 0.9])
        mean = np.mean(values)
        lines.append(f"| {grid} by {grid} | {len(values)} | {mean:.2f} | {low:.2f} to {high:.2f} |")
    lines.append(
        f"\nA random shift, turn and zoom leaves at most {max(similarity_left):.1e} pixels "
        "after the alignment, so the alignment undoes it exactly.\n"
    )
    return "\n".join(lines) + "\n"


def summarise(rows):
    lines = [
        "| Warp | Largest step (px) | Photos | Face found | Matches | Match rate (95% interval) "
        "| Mean similarity | Mean PSNR | Worst PSNR | Mean landmark residual (px) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for kind in KINDS:
        for size in MAX_PIXELS:
            group = [r for r in rows if r["kind"] == kind and r["max_pixels"] == size]
            if not group:
                continue
            found = sum(r["face_found"] for r in group)
            matches = sum(bool(r["matched"]) for r in group)
            interval = baseline.wilson_interval(matches, len(group))
            sims = [r["similarity"] for r in group if r["similarity"] is not None]
            res = [r["landmark_residual"] for r in group if r["landmark_residual"] is not None]
            psnrs = [r["psnr"] for r in group if r["psnr"] is not None]
            low, high = (100 * value for value in interval)
            lines.append(
                f"| {kind} | {size:g} | {len(group)} | {found} | {matches} "
                f"| {100 * matches / len(group):.1f}% ({low:.1f}% to {high:.1f}%) "
                f"| {sum(sims) / max(len(sims), 1):.3f} | {sum(psnrs) / max(len(psnrs), 1):.2f} "
                f"| {min(psnrs):.2f} | {sum(res) / max(len(res), 1):.2f} |"
            )
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dataset-id", required=True)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--first", type=int, default=0, help="Skip this many of the sampled photos (to split a run)"
    )
    parser.add_argument("--last", type=int, default=None, help="Stop before this sampled photo")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--models", type=Path, default=ROOT / "data" / "models")
    parser.add_argument("--force", action="store_true")
    parser.add_argument(
        "--survival-only",
        action="store_true",
        help="Only measure how much of a bend the alignment leaves. No face match, much faster",
    )
    args = parser.parse_args(argv)
    try:
        entry = datasets.get_entry(args.dataset_id)
        datasets.require_approved(entry)
        embedder = faces.OpenCVFaceModel(args.models)
    except (ValueError, faces.ModelFileError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    out = args.out or ROOT / "outputs" / f"warp-alignment-{entry.id}-seed{args.seed}"
    if not args.force and (out / "records.csv").exists():
        print(f"Error: results already exist in '{out}'. Use --force", file=sys.stderr)
        return 1
    try:
        with datasets.ImageSource(args.source, entry.skip_suffixes) as source:
            names = datasets.sample_names(source.names, args.count, args.seed)
            survival = alignment_survival(names, source.load, embedder, args.seed)
            rows = (
                []
                if args.survival_only
                else run(names, source.load, embedder, args.seed, args.first, args.last)
            )
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    out.mkdir(parents=True, exist_ok=True)
    (out / "alignment-survival.md").write_text(
        "# Share of a random bend left after a five landmark alignment\n\n" + survival,
        encoding="utf-8",
    )
    print(survival)
    if args.survival_only:
        return 0
    with open(out / "records.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    table = summarise(rows)
    (out / "report.md").write_text(
        "# Warp and alignment check\n\nRandom warps, no protection. A face lost after warping "
        "counts as no match.\n\n" + table,
        encoding="utf-8",
    )
    print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
