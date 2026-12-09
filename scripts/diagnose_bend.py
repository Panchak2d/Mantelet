"""Check whether the tuned bend lowers the face similarity, and how well the landmark model fits.

    python scripts/diagnose_bend.py --dataset-id facesynthetics \
        --source data/dataset_100.zip --models-dir data/models --count 3 --budget 3

For each photo it prints the OpenCV face similarity (to the unprotected photo, detector
landmarks, no pipeline) after 1 and after 40 tuning steps at the same budget and seed. It also
prints, for the random start of the bend, the similarity the tuning loop computes from its
moved landmarks, the similarity from the landmarks the detector finds on the bent photo, and
the largest gap in pixels between the two landmark sets beside the largest move the bend makes.
It is a diagnostic. It judges nothing. Needs the ``ml`` extra and the model files.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from mantelet import bend, datasets, faces, protect, sface_copy

ROOT = Path(__file__).resolve().parent.parent


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dataset-id", required=True)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--count", type=int, default=3)
    parser.add_argument("--budget", type=float, default=3.0)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--models-dir", type=Path, default=ROOT / "data" / "models")
    args = parser.parse_args(argv)
    try:
        entry = datasets.get_entry(args.dataset_id)
        datasets.require_approved(entry)
        face_model = faces.OpenCVFaceModel(args.models_dir)
        module = sface_copy.load_copy(args.models_dir)
        print(
            "photo | sim 1 step | sim 40 steps | start: loop sim | detector sim | gap px | move px"
        )
        with datasets.ImageSource(args.source, entry.skip_suffixes) as source:
            for name in datasets.sample_names(source.names, 20, args.seed)[1 : 1 + args.count]:
                original = source.load(name)
                pixels, landmarks = np.asarray(original), face_model.landmarks(original)
                reference = face_model.embed(original)
                if landmarks is None or reference is None:
                    continue
                sims = []
                for steps in (1, 40):
                    bent = Image.fromarray(
                        bend.bend(module, pixels, landmarks, args.budget, args.seed, steps)
                    )
                    sims.append(faces.cosine_similarity(reference, face_model.embed(bent)))
                photo = protect._tensor(pixels)
                points = torch.as_tensor(np.asarray(landmarks, dtype=np.float32))
                height, width = photo.shape[-2:]
                generator = torch.Generator().manual_seed(args.seed)
                control = torch.rand((1, 2, bend.GRID, bend.GRID), generator=generator) * 2 - 1
                control = control * args.budget
                with torch.no_grad():
                    anchor = protect.embed(
                        module,
                        protect.aligned_crop(
                            photo, protect.similarity_matrix(np.asarray(landmarks))
                        ),
                    )
                    flow = bend.flow_from_control(control, height, width)
                    bent = torch.round(bend.warp_photo(photo, flow)).clamp(0, 255)
                    moved = bend.moved_landmarks(points, flow)
                    matrix = bend.similarity_from_landmarks(moved)
                    loop_sim = float(
                        (
                            protect.embed(module, bend._crop(bent, matrix, (0, 0), True)) * anchor
                        ).sum()
                    )
                    found = face_model.landmarks(
                        Image.fromarray(bent[0].numpy().transpose(1, 2, 0).astype(np.uint8))
                    )
                    detector_sim = float(
                        (
                            protect.embed(
                                module,
                                protect.aligned_crop(
                                    bent, protect.similarity_matrix(np.asarray(found))
                                ),
                            )
                            * anchor
                        ).sum()
                    )
                gap = float(np.abs(moved.numpy() - np.asarray(found)).max())
                move = float(np.abs(moved.numpy() - np.asarray(landmarks)).max())
                print(
                    f"{name} | {sims[0]:.3f} | {sims[1]:.3f} | {loop_sim:.3f} | "
                    f"{detector_sim:.3f} | {gap:.2f} | {move:.2f}"
                )
    except (ValueError, faces.ModelFileError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
