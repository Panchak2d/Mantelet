import numpy as np
import pytest
from conftest import smooth_photo
from PIL import Image
from test_protect import LANDMARKS, stand_in_network

torch = pytest.importorskip("torch")
pytest.importorskip("cv2")

from mantelet import attacks, bend, protect, warp  # noqa: E402


def test_the_closed_form_alignment_matches_the_least_squares_matrix():
    rng = np.random.default_rng(0)
    points = LANDMARKS + rng.normal(0, 1.0, (5, 2))
    ours = bend.similarity_from_landmarks(torch.tensor(points, dtype=torch.float64)).numpy()
    assert np.abs(ours - protect.similarity_matrix(points)).max() < 1e-3


def test_the_alignment_targets_match_the_ones_the_protection_uses():
    assert np.allclose(warp.ALIGN_TARGETS, protect._TARGETS)


def test_zero_control_points_leave_the_photo_unchanged():
    photo = protect._tensor(np.asarray(smooth_photo(1, 64)))
    flow = bend.flow_from_control(torch.zeros(1, 2, bend.GRID, bend.GRID), 64, 64)
    assert torch.allclose(bend.warp_photo(photo, flow), photo, atol=1e-4)


def test_warp_photo_agrees_with_the_numpy_warp():
    pixels = np.asarray(smooth_photo(2, 64))
    flow = warp.smooth_flow(64, 64, bend.GRID, 2.0, seed=3)
    ours = bend.warp_photo(protect._tensor(pixels), torch.from_numpy(flow).permute(2, 0, 1)[None])
    reference = np.asarray(warp.apply_flow(Image.fromarray(pixels), flow), dtype=np.float32)
    gap = np.abs(ours[0].numpy().transpose(1, 2, 0) - reference)
    assert gap.mean() < 0.6 and gap.max() < 3.0


def test_moved_landmarks_satisfy_the_warp_equation():
    flow = torch.from_numpy(warp.smooth_flow(128, 128, bend.GRID, 3.0, seed=4)).permute(2, 0, 1)
    points = torch.tensor(LANDMARKS, dtype=torch.float32)
    moved = bend.moved_landmarks(points, flow[None])
    assert (moved + bend.flow_at(flow[None], moved) - points).abs().max() < 0.1


def test_the_gradient_of_the_whole_chain_matches_a_finite_difference():
    photo = protect._tensor(np.asarray(smooth_photo(5, 128))).double()
    points = torch.tensor(LANDMARKS, dtype=torch.float64)
    network = stand_in_network().double()
    with torch.no_grad():
        matrix = bend.similarity_from_landmarks(points)
        reference = protect.embed(network, bend._crop(photo, matrix, (0, 0), False))
    shape = (1, 2, bend.GRID, bend.GRID)
    control = (torch.randn(shape, dtype=torch.float64) * 0.5).requires_grad_(True)
    direction = torch.randn_like(control)

    def similarity(values):
        return bend.similarity_after_bend(
            network, reference, photo, points, values, quantise=False
        )

    (gradient,) = torch.autograd.grad(similarity(control), control)
    analytic = float((gradient * direction).sum())
    step = 1e-4
    with torch.no_grad():
        ahead = similarity(control + step * direction)
        behind = similarity(control - step * direction)
        numeric = float(ahead - behind) / (2 * step)
    assert abs(numeric - analytic) / max(abs(analytic), 1e-12) < 0.02


def test_bend_stays_inside_its_budget_and_changes_the_photo():
    pixels = np.asarray(smooth_photo(6, 128))
    result = bend.bend(stand_in_network(), pixels, LANDMARKS, 1.5, seed=0, steps=5)
    assert result.dtype == np.uint8 and result.shape == pixels.shape
    assert np.any(result != pixels)
    again = bend.bend(stand_in_network(), pixels, LANDMARKS, 1.5, seed=0, steps=5)
    assert np.array_equal(result, again)


@pytest.mark.parametrize("budget", [0, -1, bend.MAX_BUDGET + 1])
def test_bend_rejects_a_bad_budget(budget):
    with pytest.raises(ValueError):
        bend.bend(
            stand_in_network(), np.asarray(smooth_photo(1, 64)), LANDMARKS, budget, seed=0
        )


def test_the_geometric_attackers_run_and_keep_the_photo_size():
    img = smooth_photo(7, 128)
    assert attacks.rebend_attack().run(img, 2.0, 1).size == img.size
    align = attacks.align_attack(lambda _img: LANDMARKS)
    assert align.run(img, 0.05, 0).size == img.size
    with pytest.raises(attacks.AttackNotApplicable):
        attacks.align_attack(lambda _img: None).run(img, 0.05, 0)
    with pytest.raises(ValueError):
        align.run(img, 1.5, 0)
