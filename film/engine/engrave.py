"""Banded colour separations — the "engraved" ink look of 70s animation.

A continuous-tone image is reduced to a small row of flat inks. Light maps
to the first ink, dark to the last. The result is closer to a screen-printed
cel than to a gradient.
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

from .studio import hexc


def engrave(
    img: Image.Image,
    levels: list[tuple[int, int, int]] | list[str],
    *,
    bands: int | None = None,
    gamma: float = 1.0,
    smooth: float = 0.0,
    grain: float = 0.018,
    seed: int = 0,
) -> Image.Image:
    """Map luminance into `bands` flat inks taken from `levels` (light→dark).

    `bands` defaults to len(levels); with fewer bands, ink rows are sampled.
    """
    if levels and isinstance(levels[0], str):
        levels = [hexc(c) for c in levels]  # type: ignore[list-item]
    n = len(levels)
    bands = bands or n
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    lum = np.clip((lum / 255.0) ** gamma, 0, 1)

    if grain and seed is not None:
        rng = np.random.default_rng(10_003 + seed)
        # very fine stipple so the flats don't look like a JPEG gradient
        s = rng.random(lum.shape).astype(np.float32)
        lum = np.clip(lum + (s - 0.5) * grain, 0, 1)

    if smooth:
        lum = np.asarray(
            Image.fromarray((lum * 255).astype(np.uint8)).filter(
                ImageFilter.GaussianBlur(smooth)
            ),
            dtype=np.float32,
        ) / 255.0

    # band selection: 0 = darkest
    idx = np.clip((lum * (bands - 1) + 0.5).astype(np.int32), 0, bands - 1)
    pick = [
        levels[int(round(i * (n - 1) / max(1, bands - 1)))] for i in range(bands)
    ]
    out = np.zeros_like(arr)
    for i, c in enumerate(pick):
        out[idx == i] = c
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")
