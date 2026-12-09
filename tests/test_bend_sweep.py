import pytest

pytest.importorskip("torch")
sweep = pytest.importorskip("run_bend_sweep")


def row(budget, mean, worst, ssim=0.95):
    return {"budget": budget, "mean_psnr": mean, "worst_psnr": worst, "worst_ssim": ssim}


def test_the_budget_nearest_37_db_is_picked_among_usable_budgets():
    summaries = [row(0.5, 42.0, 35.0), row(1.0, 37.4, 31.0), row(1.5, 36.2, 30.5)]
    assert sweep.pick_budget(summaries) == {"budget": 1.0, "equal_footing": True}


def test_a_budget_that_breaks_the_floor_is_never_picked():
    summaries = [row(1.0, 37.1, 29.0), row(1.5, 36.5, 30.5, ssim=0.88), row(0.5, 40.0, 34.0)]
    assert sweep.pick_budget(summaries) == {"budget": 0.5, "equal_footing": False}


def test_no_usable_budget_picks_nothing():
    assert sweep.pick_budget([row(0.25, 36.0, 28.0)]) == {"budget": None, "equal_footing": False}


@pytest.mark.parametrize(
    "mean, expected", [(36.0, True), (38.0, True), (35.9, False), (38.1, False)]
)
def test_the_window_is_one_db_each_side_of_37(mean, expected):
    assert sweep.pick_budget([row(1.0, mean, 31.0)])["equal_footing"] is expected


def test_summarise_counts_matches_and_finds_the_worst_photo():
    rows = [
        {"budget": 1.0, "psnr": 38.0, "ssim": 0.96, "matched": True},
        {"budget": 1.0, "psnr": 34.0, "ssim": 0.93, "matched": False},
    ]
    (summary,) = sweep.summarise(rows)
    assert summary["mean_psnr"] == 36.0 and summary["worst_psnr"] == 34.0
    assert summary["worst_ssim"] == 0.93 and summary["matches"] == 1
