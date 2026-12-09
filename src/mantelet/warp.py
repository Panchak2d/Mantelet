"""Smooth random warps, for checking how a face match reacts to a non-rigid change.

A warp moves pixels. The flow field gives, for every output pixel, how far to look
in the input photo: ``output(x) = input(x + flow(x))``, in pixels of the photo.
``smooth_flow`` is a random warp that bends the face without a pattern. ``similarity_flow``
is a random shift, turn and zoom, to first order, with no bending. A face match that
aligns on five landmarks should cancel the second kind and not the first.

Neither is a protection. They are random, not tuned.
"""

from __future__ import annotations

import cv2
import numpy as np
from PIL import Image

# The five target points of OpenCV's face alignment, in the 112 by 112 crop.
ALIGN_TARGETS = np.array(
    [
        [38.2946, 51.6963],
        [73.5318, 51.5014],
        [56.0252, 71.7366],
        [41.5493, 92.3655],
        [70.7299, 92.2041],
    ]
)


def _scale_to_peak(flow: np.ndarray, max_pixels: float) -> np.ndarray:
    peak = float(np.sqrt((flow.astype(np.float64) ** 2).sum(axis=2)).max())
    if peak == 0.0:
        raise ValueError("the random flow is zero everywhere")
    return (flow * (max_pixels / peak)).astype(np.float32)


def smooth_flow(height: int, width: int, grid: int, max_pixels: float, seed: int) -> np.ndarray:
    """A random bending flow of shape (height, width, 2), with its largest step at ``max_pixels``.

    The flow is a ``grid`` by ``grid`` array of random steps, enlarged with bicubic
    interpolation, so it is smooth on a scale of about ``min(height, width) / grid``.
    """
    if grid < 2 or max_pixels < 0:
        raise ValueError("grid must be at least 2 and max_pixels must not be negative")
    coarse = np.random.default_rng(seed).standard_normal((grid, grid, 2)).astype(np.float32)
    flow = cv2.resize(coarse, (width, height), interpolation=cv2.INTER_CUBIC)
    return _scale_to_peak(flow, max_pixels)


def similarity_flow(height: int, width: int, max_pixels: float, seed: int) -> np.ndarray:
    """A random shift, turn and zoom about the centre, as a flow of largest step ``max_pixels``.

    It is exact to first order, which is enough for steps of a few pixels.
    """
    if max_pixels < 0:
        raise ValueError("max_pixels must not be negative")
    turn, zoom, shift_x, shift_y = np.random.default_rng(seed).standard_normal(4)
    columns, rows = np.meshgrid(np.arange(width), np.arange(height))
    x = columns - (width - 1) / 2
    y = rows - (height - 1) / 2
    radius = float(np.hypot(width, height)) / 2
    flow = np.stack(
        [
            -turn / radius * y + zoom / radius * x + shift_x,
            turn / radius * x + zoom / radius * y + shift_y,
        ],
        axis=2,
    )
    return _scale_to_peak(flow, max_pixels)


def apply_flow(img: Image.Image, flow: np.ndarray) -> Image.Image:
    """Warp an RGB photo with a flow of its own size. Edges are mirrored."""
    array = np.asarray(img)
    if array.ndim != 3 or flow.shape != (*array.shape[:2], 2):
        raise ValueError("the flow must have the height and width of the photo and 2 channels")
    height, width = array.shape[:2]
    columns, rows = np.meshgrid(
        np.arange(width, dtype=np.float32), np.arange(height, dtype=np.float32)
    )
    warped = cv2.remap(
        array,
        columns + flow[:, :, 0],
        rows + flow[:, :, 1],
        interpolation=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REFLECT_101,
    )
    return Image.fromarray(warped)


def fit_similarity(source: np.ndarray, target: np.ndarray) -> np.ndarray:
    """The 2 by 3 matrix of the best shift, turn and zoom that maps ``source`` onto ``target``.

    Both are (n, 2) arrays of at least 3 points, as ``cv2.estimateAffinePartial2D`` takes
    them. It is the least squares fit that OpenCV's face alignment makes on five landmarks.
    """
    first = np.asarray(source, dtype=np.float64)
    second = np.asarray(target, dtype=np.float64)
    if first.shape != second.shape or first.ndim != 2 or first.shape[1] != 2 or len(first) < 3:
        raise ValueError("expected two arrays of at least 3 points, each of shape (n, 2)")
    first_mean = first.mean(axis=0)
    second_mean = second.mean(axis=0)
    first_centred = first - first_mean
    cross = (second - second_mean).T @ first_centred / len(first)
    left, singular, right = np.linalg.svd(cross)
    signs = np.array([1.0, -1.0 if np.linalg.det(cross) < 0 else 1.0])
    rotation = left @ np.diag(signs) @ right
    spread = float(np.sum(first_centred**2) / len(first))
    if spread == 0.0:
        raise ValueError("the source points are all the same point")
    scale = float(singular @ signs) / spread
    return np.hstack([scale * rotation, (second_mean - scale * rotation @ first_mean)[:, None]])


def similarity_residual(source: np.ndarray, target: np.ndarray) -> float:
    """Root mean square distance left after the best shift, turn and zoom of ``source``.

    Both are (n, 2) arrays of at least 3 points. This is the part of a change in the points
    that no similarity transform can undo. Points that only moved by a similarity give
    about zero.
    """
    matrix = fit_similarity(source, target)
    fitted = np.asarray(source, dtype=np.float64) @ matrix[:, :2].T + matrix[:, 2]
    return float(np.sqrt(np.mean(np.sum((fitted - np.asarray(target)) ** 2, axis=1))))


def _sample(flow: np.ndarray, points: np.ndarray) -> np.ndarray:
    """The flow at (x, y) points, read with bilinear interpolation. Points are kept inside."""
    height, width = flow.shape[:2]
    x = np.clip(points[:, 0], 0, width - 1)
    y = np.clip(points[:, 1], 0, height - 1)
    x0 = np.minimum(np.floor(x).astype(int), width - 2)
    y0 = np.minimum(np.floor(y).astype(int), height - 2)
    fx = (x - x0)[:, None]
    fy = (y - y0)[:, None]
    top = flow[y0, x0] * (1 - fx) + flow[y0, x0 + 1] * fx
    bottom = flow[y0 + 1, x0] * (1 - fx) + flow[y0 + 1, x0 + 1] * fx
    return top * (1 - fy) + bottom * fy


def displacement_after_alignment(
    flow: np.ndarray, landmarks: np.ndarray, points: np.ndarray
) -> tuple[float, float]:
    """Root mean square displacement at ``points`` before and after a five landmark alignment.

    The alignment is assumed to find the landmarks where the flow moved them and to undo
    the best shift, turn and zoom of those landmarks. What it cannot undo is the rest of
    the flow. ``points`` are where to measure, in photo pixels, for example the pixels the
    face model reads. The first number is the size of the flow there, the second is what
    is left of it. A flow that is a similarity leaves about zero.
    """
    landmarks = np.asarray(landmarks, dtype=np.float64)
    points = np.asarray(points, dtype=np.float64)
    matrix = fit_similarity(landmarks, landmarks + _sample(flow, landmarks))
    undone = points @ matrix[:, :2].T + matrix[:, 2] - points
    shown = _sample(flow, points)
    return (
        float(np.sqrt(np.mean(np.sum(shown**2, axis=1)))),
        float(np.sqrt(np.mean(np.sum((shown - undone) ** 2, axis=1)))),
    )


def align_landmarks_flow(height: int, width: int, landmarks: np.ndarray) -> np.ndarray:
    """A flow that puts five landmarks where the alignment template wants them, up to a similarity.

    The similarity that takes the landmarks to the template points is fitted first, and
    the points are taken back to the photo with its inverse. A thin plate spline then moves
    each landmark exactly onto its template point and bends the rest of the photo smoothly.
    Applying the flow removes the part of a warp that moves the landmarks relative to each
    other. It cannot undo a change that leaves the five landmarks where they were.
    """
    points = np.asarray(landmarks, dtype=np.float64)
    if points.shape != (5, 2):
        raise ValueError(f"expected five landmarks of shape (5, 2), got {points.shape}")
    matrix = fit_similarity(points, ALIGN_TARGETS)
    linear, shift = matrix[:, :2], matrix[:, 2]
    wanted = (ALIGN_TARGETS - shift) @ np.linalg.inv(linear).T

    def kernel(first: np.ndarray, second: np.ndarray) -> np.ndarray:
        squared = np.sum((first[:, None, :] - second[None, :, :]) ** 2, axis=2)
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(squared > 0, 0.5 * squared * np.log(squared), 0.0)

    system = np.zeros((8, 8))
    system[:5, :5] = kernel(wanted, wanted)
    system[:5, 5:] = np.hstack([np.ones((5, 1)), wanted])
    system[5:, :5] = system[:5, 5:].T
    right = np.vstack([points, np.zeros((3, 2))])
    weights, affine = np.linalg.solve(system, right)[:5], np.linalg.solve(system, right)[5:]
    columns, rows = np.meshgrid(np.arange(width), np.arange(height))
    grid = np.stack([columns.ravel(), rows.ravel()], axis=1).astype(np.float64)
    source = kernel(grid, wanted) @ weights + np.hstack([np.ones((len(grid), 1)), grid]) @ affine
    return (source - grid).reshape(height, width, 2).astype(np.float32)
