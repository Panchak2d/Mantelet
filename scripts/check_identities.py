"""List the most similar pairs of different photos in an approved dataset.

    python scripts/fetch_models.py
    python scripts/check_identities.py --dataset-id facesynthetics \\
        --source data/dataset_100.zip

The false match rate in the baseline assumes that two different photos show two
different people. Open the photos of the top pairs and look. If two of them show one
person, that rate is too high. Nothing is written to disk.
"""

import argparse
import sys
from pathlib import Path

from mantelet import baseline, datasets, faces

ROOT = Path(__file__).resolve().parent.parent


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dataset-id", required=True, help="Id from the dataset register")
    parser.add_argument("--source", required=True, type=Path, help="Folder or zip of photos")
    parser.add_argument("--top", type=int, default=15, help="How many pairs to list")
    parser.add_argument("--models", type=Path, default=ROOT / "data" / "models")
    args = parser.parse_args(argv)

    try:
        entry = datasets.get_entry(args.dataset_id)
        datasets.require_approved(entry)
        embedder = faces.OpenCVFaceModel(args.models)
        with datasets.ImageSource(args.source, entry.skip_suffixes) as source:
            names, vectors = [], []
            for name in source.names:
                vector = embedder.embed(source.load(name))
                if vector is None:
                    print(f"no face found: {name}")
                    continue
                names.append(name)
                vectors.append(vector)
    except (OSError, ValueError, faces.ModelFileError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    summary = baseline.impostor_summary(vectors)
    if summary is None:
        print("Error: fewer than two photos with a face", file=sys.stderr)
        return 1
    print(f"{len(names)} photos, {summary['pairs']} pairs")
    print(f"pairs at or above {faces.COSINE_MATCH_THRESHOLD}: {summary['false_matches']}")
    print(f"top {args.top} pairs:")
    for similarity, first, second in baseline.closest_pairs(names, vectors, args.top):
        print(f"  {similarity:.3f}  {first}  {second}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
