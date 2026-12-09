import csv

from mantelet import arms

RECORD_FIELDS = (
    "image,protection,attack,level,strength,psnr,ssim,admissible,survival,"
    "original_face_found,similarity,face_match,edit_success"
).split(",")
PIPELINE_FIELDS = "image,protection,centre,random,aligned,worst,face_match,similarity".split(",")


def write(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows({f: row.get(f, "") for f in fields} for row in rows)


def make_run(folder, protection, photos, attack_similarity, centre=0.9):
    """photos maps name to (protected admissible, unprotected similarity)."""
    records, pipeline = [], []
    for name, (admissible, base) in photos.items():
        pipeline.append(
            {"image": name, "protection": "none", "similarity": base, "face_match": base >= 0.363}
        )
        pipeline.append({"image": name, "protection": protection, "centre": centre})
        records.append(
            {
                "image": name,
                "protection": protection,
                "attack": "identity",
                "admissible": admissible,
                "original_face_found": True,
            }
        )
        for attack in arms.SECOND_GROUP:
            similarity = attack_similarity.get((name, attack), 0.0)
            records.append(
                {
                    "image": name,
                    "protection": protection,
                    "attack": attack,
                    "admissible": True,
                    "original_face_found": True,
                    "similarity": similarity,
                }
            )
    folder.mkdir(parents=True)
    write(folder / "records.csv", RECORD_FIELDS, records)
    write(folder / "pipeline.csv", PIPELINE_FIELDS, pipeline)


def test_drop_counts_lost_face_as_win_and_skips_unmatched_baseline(tmp_path):
    photos = {"a": (True, 0.9), "b": (True, 0.9), "c": (True, 0.9), "d": (True, 0.2)}
    sims = {("a", "rebend"): 0.8, ("b", "align5"): 0.1, ("c", "noise-then-jpeg"): ""}
    make_run(tmp_path / "run", "bend-0.5", photos, sims)
    records, pipeline = arms.read_run(tmp_path / "run")
    first = arms.judge_group(records, pipeline, "bend-0.5", "first")
    second = arms.judge_group(records, pipeline, "bend-0.5", "second")
    assert first["counted"] == 3 and first["wins"] == 1 and abs(first["drop"] - 200 / 3) < 1e-9
    assert second["wins"] == 2


def test_group_missing_an_attacker_is_not_run(tmp_path):
    make_run(tmp_path / "run", "p", {"a": (True, 0.9)}, {})
    records, pipeline = arms.read_run(tmp_path / "run")
    records = [r for r in records if r["attack"] != "align5"]
    judge = arms.judge_group(records, pipeline, "p", "second")
    assert judge
    assert judge["ran"] is False and judge["missing"] == ["align5"]
    assert arms.judge_group(records, pipeline, "p", "first")["ran"] is True


def test_floor_failure_blocks_pass_and_strict_threshold_is_secondary(tmp_path):
    photos = {"a": (True, 0.9), "b": (False, 0.9)}
    sims = {("a", "noise-then-jpeg"): 0.4}
    make_run(tmp_path / "run", "p", photos, sims, centre=0.9)
    records, pipeline = arms.read_run(tmp_path / "run")
    gate = arms.judge_group(records, pipeline, "p", "first")
    strict = arms.judge_group(records, pipeline, "p", "first", arms.STRICT_THRESHOLD)
    assert gate["below_floor"] == ["b"] and gate["wins"] == 1 and not gate["passes"]
    assert strict["wins"] == 0 and strict["drop"] == 100.0
    results = arms.judge_runs(
        [
            {
                "arm": "bend",
                "seed": 0,
                "folder": tmp_path / "run",
                "protection": "p",
                "equal_footing": False,
            }
        ]
    )
    verdict = arms.verdicts(results)[0]
    assert verdict["group"] == "second" and verdict["state"] == "no pass"


def test_baseline_figure_has_one_row_per_condition_and_rejects_bad_counts(tmp_path):
    from mantelet import baselinegraph

    path = tmp_path / "records.csv"
    write(
        path,
        ["condition", "original_face_found", "matched"],
        [
            {"condition": c, "original_face_found": True, "matched": m}
            for c, m in (("identity", True), ("identity", True), ("noise", True), ("noise", False))
        ],
    )
    rows = baselinegraph.match_counts(path)
    assert rows == [("identity", 2, 2), ("noise", 1, 2)]
    svg = baselinegraph.render_baseline_graph(rows, "t")
    assert svg.count("<circle") == 2
    try:
        baselinegraph.render_baseline_graph([("x", 3, 2)], "t")
    except ValueError:
        return
    raise AssertionError("expected ValueError")
