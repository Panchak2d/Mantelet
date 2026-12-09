"""A protection that bends the face instead of adding to it.

The change is a smooth flow field, not an additive pattern, so a denoiser has nothing to
subtract. The flow is a small grid of control points enlarged to the photo with bicubic
interpolation, tuned by projected gradient descent through a differentiable warp, the same
five landmark alignment OpenCV uses, and the PyTorch copy of SFace. The five landmarks move
with the flow, as a detector would find them on the bent photo. Tuning goes through a random
shift and a differentiable JPEG, as ``pgd-jpeg`` does. A photo with no face found is returned
unchanged. Needs the ``ml`` extra.
"""

from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image

from mantelet import diffjpeg, faces, protect, toy, warp

GRID = 6
MAX_BUDGET = 8.0
LANDMARK_ITERATIONS = 2


def similarity_from_landmarks(points: torch.Tensor) -> torch.Tensor:
    """The 2 by 3 matrix of the similarity that maps five landmarks onto the alignment targets.

    It is the least squares fit in closed form, so it can be differentiated. It equals
    ``protect.similarity_matrix`` unless the fit would need a mirror image.
    """
    targets = torch.as_tensor(warp.ALIGN_TARGETS, dtype=points.dtype, device=points.device)
    source_mean, target_mean = points.mean(dim=0), targets.mean(dim=0)
    source, target = points - source_mean, targets - target_mean
    spread = (source**2).sum()
    cosine = (source * target).sum() / spread
    sine = (source[:, 0] * target[:, 1] - source[:, 1] * target[:, 0]).sum() / spread
    linear = torch.stack([torch.stack([cosine, -sine]), torch.stack([sine, cosine])])
    return torch.cat([linear, (target_mean - linear @ source_mean)[:, None]], dim=1)


def _crop(
    view: torch.Tensor, matrix: torch.Tensor, offset: tuple[int, int], quantise: bool
) -> torch.Tensor:
    """The aligned 112 by 112 crop of ``view``, the photo with ``offset`` cut off its top left.

    ``matrix`` maps photo coordinates to crop coordinates. Rounding follows
    ``protect.aligned_crop``.
    """
    height, width = view.shape[-2:]
    columns, rows = torch.meshgrid(
        torch.arange(protect.CROP, dtype=view.dtype, device=view.device),
        torch.arange(protect.CROP, dtype=view.dtype, device=view.device),
        indexing="xy",
    )
    crop_points = torch.stack([columns, rows], dim=-1).reshape(-1, 2)
    photo_points = (crop_points - matrix[:, 2]) @ torch.linalg.inv(matrix[:, :2]).T
    source = photo_points - torch.tensor(offset, dtype=view.dtype, device=view.device)
    grid = _normalised(source[:, 0], source[:, 1], height, width)
    grid = grid.reshape(1, protect.CROP, protect.CROP, 2)
    crop = F.grid_sample(view, grid, mode="bilinear", padding_mode="zeros", align_corners=True)
    return crop + (torch.round(crop) - crop).detach() if quantise else crop


def flow_from_control(control: torch.Tensor, height: int, width: int) -> torch.Tensor:
    """Enlarge control points (1, 2, g, g) to a flow (1, 2, h, w) with bicubic interpolation."""
    return F.interpolate(control, size=(height, width), mode="bicubic", align_corners=True)


def _normalised(
    points_x: torch.Tensor, points_y: torch.Tensor, height: int, width: int
) -> torch.Tensor:
    return torch.stack(
        [2 * points_x / max(width - 1, 1) - 1, 2 * points_y / max(height - 1, 1) - 1], dim=-1
    )


def warp_photo(photo: torch.Tensor, flow: torch.Tensor) -> torch.Tensor:
    """``output(x) = photo(x + flow(x))`` with bilinear sampling and mirrored edges."""
    height, width = photo.shape[-2:]
    rows, columns = torch.meshgrid(
        torch.arange(height, dtype=photo.dtype, device=photo.device),
        torch.arange(width, dtype=photo.dtype, device=photo.device),
        indexing="ij",
    )
    grid = _normalised(columns + flow[0, 0], rows + flow[0, 1], height, width)[None]
    return F.grid_sample(
        photo, grid, mode="bilinear", padding_mode="reflection", align_corners=True
    )


def flow_at(flow: torch.Tensor, points: torch.Tensor) -> torch.Tensor:
    """The flow (n, 2) at (x, y) points, read with bilinear interpolation."""
    height, width = flow.shape[-2:]
    grid = _normalised(points[:, 0], points[:, 1], height, width).reshape(1, 1, -1, 2)
    sampled = F.grid_sample(flow, grid, mode="bilinear", padding_mode="border", align_corners=True)
    return sampled[0, :, 0, :].T


def moved_landmarks(points: torch.Tensor, flow: torch.Tensor) -> torch.Tensor:
    """Where the landmarks sit in the warped photo: x with ``x + flow(x) = point``, by iteration."""
    moved = points
    for _ in range(LANDMARK_ITERATIONS):
        moved = points - flow_at(flow, moved)
    return moved


def similarity_after_bend(
    module,
    reference: torch.Tensor,
    photo: torch.Tensor,
    points: torch.Tensor,
    control: torch.Tensor,
    offset: tuple[int, int] = (0, 0),
    quality: int | None = None,
    quantise: bool = True,
) -> torch.Tensor:
    """The face similarity to the unprotected face after the bend, a cut and an optional JPEG."""
    height, width = photo.shape[-2:]
    flow = flow_from_control(control, height, width)
    left, top = offset
    view = warp_photo(photo, flow)[:, :, top:, left:]
    if quality is not None:
        view = diffjpeg.jpeg(view, quality)
    matrix = similarity_from_landmarks(moved_landmarks(points, flow))
    return (protect.embed(module, _crop(view, matrix, offset, quantise)) * reference).sum()


def bend(
    module,
    pixels: np.ndarray,
    landmarks: np.ndarray,
    budget: float,
    seed: int,
    steps: int = protect.PGD_STEPS,
) -> np.ndarray:
    """Return a copy of ``pixels`` (uint8, h by w by 3) bent by a flow tuned to lose the face.

    ``budget`` is the largest value of a control point in pixels. The step is ``budget / 20``
    with a random start and 40 steps. Control points that never get a gradient are set to
    zero, so the bend stays near the face.
    """
    if pixels.dtype != np.uint8 or pixels.ndim != 3 or pixels.shape[2] != 3:
        raise ValueError(f"expected a uint8 array of shape (h, w, 3), got {pixels.shape}")
    if not 0 < budget <= MAX_BUDGET:
        raise ValueError(f"budget must be above 0 and at most {MAX_BUDGET}, got {budget!r}")
    if steps < 1:
        raise ValueError(f"steps must be at least 1, got {steps}")
    generator = torch.Generator().manual_seed(seed)
    choices = np.random.default_rng(seed)
    photo = protect._tensor(pixels)
    points = torch.as_tensor(np.asarray(landmarks, dtype=np.float32))
    height, width = photo.shape[-2:]
    with torch.no_grad():
        reference = protect.embed(
            module,
            protect.aligned_crop(photo, protect.similarity_matrix(np.asarray(landmarks))),
        )
    control = (torch.rand((1, 2, GRID, GRID), generator=generator) * 2 - 1) * budget
    touched = torch.zeros(control.shape, dtype=torch.bool)
    step_size = budget * protect.PGD_STEP_FRACTION
    for _ in range(steps):
        control.requires_grad_(True)
        left, top = (int(v) for v in choices.integers(0, protect.EOT_MAX_SHIFT + 1, 2))
        low, high = protect.EOT_QUALITY_RANGE
        quality = int(choices.integers(low, high + 1))
        similarity = similarity_after_bend(
            module, reference, photo, points, control, (left, top), quality
        )
        (gradient,) = torch.autograd.grad(similarity, control)
        with torch.no_grad():
            touched |= gradient != 0
            control = (control - step_size * gradient.sign()) * touched
            control = torch.clamp(control, -budget, budget)
    with torch.no_grad():
        bent = warp_photo(photo, flow_from_control(control, height, width))
    changed = torch.clamp(torch.round(bent), 0, 255)
    return changed[0].numpy().transpose(1, 2, 0).astype(np.uint8)


def bend_protection(
    name: str, module, face_model: faces.OpenCVFaceModel, budget: float
) -> toy.Protection:
    """A protection that applies ``bend`` to the face in each photo."""

    def apply(img: Image.Image, seed: int) -> Image.Image:
        landmarks = face_model.landmarks(img)
        if landmarks is None:
            return img
        return Image.fromarray(bend(module, np.asarray(img), landmarks, budget, seed))

    return toy.Protection(
        name,
        f"A smooth bend of the face against a PyTorch copy of SFace, control points up to "
        f"{budget} pixels, with a differentiable JPEG in the loop",
        apply,
    )
