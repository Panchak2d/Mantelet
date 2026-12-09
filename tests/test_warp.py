import numpy as np
import pytest
from PIL import Image

from mantelet import warp

LANDMARKS = np.array(
    [[190.0, 230.0], [320.0, 228.0], [256.0, 300.0], [205.0, 360.0], [310.0, 358.0]]
)


def moved(points, flow):
    columns = np.round(points[:, 0]).astype(int)
    rows = np.round(points[:, 1]).astype(int)
    return points + flow[rows, columns]


def test_smooth_flow_has_the_requested_peak_and_is_repeatable():
    flow = warp.smooth_flow(128, 96, 6, 3.0, seed=1)
    assert flow.shape == (128, 96, 2)
    assert np.sqrt((flow**2).sum(axis=2)).max() == pytest.approx(3.0, rel=1e-5)
    assert np.array_equal(flow, warp.smooth_flow(128, 96, 6, 3.0, seed=1))
    assert not np.array_equal(flow, warp.smooth_flow(128, 96, 6, 3.0, seed=2))


@pytest.mark.parametrize("bad", [{"grid": 1, "max_pixels": 1.0}, {"grid": 6, "max_pixels": -1.0}])
def test_smooth_flow_rejects_bad_settings(bad):
    with pytest.raises(ValueError):
        warp.smooth_flow(32, 32, seed=0, **bad)


def test_a_flow_of_size_zero_is_the_zero_flow():
    assert not warp.smooth_flow(32, 32, 6, 0.0, seed=0).any()
    assert not warp.similarity_flow(32, 32, 0.0, seed=0).any()


def test_similarity_flow_leaves_nothing_for_a_similarity_fit_to_miss():
    flow = warp.similarity_flow(512, 512, 8.0, seed=3)
    assert np.sqrt((flow**2).sum(axis=2)).max() == pytest.approx(8.0, rel=1e-5)
    assert warp.similarity_residual(moved(LANDMARKS, flow), LANDMARKS) < 0.01


def test_bending_flow_leaves_a_residual_that_a_similarity_fit_cannot_remove():
    residuals = []
    for seed in range(10):
        flow = warp.smooth_flow(512, 512, 6, 8.0, seed)
        residuals.append(warp.similarity_residual(moved(LANDMARKS, flow), LANDMARKS))
    assert np.mean(residuals) > 0.5


def test_similarity_residual_is_zero_for_a_turned_and_scaled_copy():
    angle = 0.1
    rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    other = 1.2 * LANDMARKS @ rotation.T + np.array([5.0, -3.0])
    assert warp.similarity_residual(LANDMARKS, other) < 1e-9


@pytest.mark.parametrize(
    "first, second",
    [
        (np.zeros((2, 2)), np.zeros((2, 2))),
        (np.zeros((4, 2)), np.ones((3, 2))),
        (np.ones((4, 2)), np.zeros((4, 2))),
    ],
)
def test_similarity_residual_rejects_bad_points(first, second):
    with pytest.raises(ValueError):
        warp.similarity_residual(first, second)


def test_apply_flow_with_zero_flow_changes_nothing():
    gradient = np.tile(np.arange(64, dtype=np.uint8) * 4, (48, 1))
    img = Image.fromarray(np.stack([gradient] * 3, axis=2))
    result = warp.apply_flow(img, np.zeros((48, 64, 2), np.float32))
    assert np.array_equal(np.asarray(result), np.asarray(img))


def test_apply_flow_shifts_the_photo_by_the_flow():
    gradient = np.tile(np.arange(64, dtype=np.uint8) * 4, (48, 1))
    img = Image.fromarray(np.stack([gradient] * 3, axis=2))
    flow = np.zeros((48, 64, 2), np.float32)
    flow[:, :, 0] = 1.0
    shifted = np.asarray(warp.apply_flow(img, flow))
    assert np.array_equal(shifted[:, 10:50, 0], gradient[:, 11:51])


def test_apply_flow_rejects_a_flow_of_the_wrong_size():
    img = Image.new("RGB", (64, 48))
    with pytest.raises(ValueError):
        warp.apply_flow(img, np.zeros((64, 48, 2), np.float32))


def test_align_flow_moves_the_landmarks_onto_the_template_and_a_similarity_costs_nothing():
    height = width = 512
    turned = np.array([[np.cos(0.1), -np.sin(0.1)], [np.sin(0.1), np.cos(0.1)]])
    points = 3.0 * warp.ALIGN_TARGETS @ turned.T + np.array([60.0, 40.0])
    assert np.abs(warp.align_landmarks_flow(height, width, points)).max() < 1e-3
    bent = points + np.array([[2, 0], [0, 3], [-2, 1], [1, -2], [0, 2]], dtype=float)
    flow = warp.align_landmarks_flow(height, width, bent)
    columns = np.round(bent[:, 0]).astype(int)
    rows = np.round(bent[:, 1]).astype(int)
    assert np.abs(flow[rows, columns]).max() > 1.0


def test_align_flow_rejects_the_wrong_number_of_landmarks():
    with pytest.raises(ValueError):
        warp.align_landmarks_flow(64, 64, np.zeros((4, 2)))
