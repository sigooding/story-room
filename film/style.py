"""Palette sampled from the generated plates, and shared small helpers."""

from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageFilter

from engine.studio import font


def clamp01(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def ease(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def ease_in(t):
    t = clamp01(t)
    return t * t * t


def ease_out(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    t = clamp01(t)
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def pulse(t, period, phase=0.0):
    return 0.5 + 0.5 * math.sin(t * math.tau / period + phase)


# Inks lifted from the plates
INK = (26, 34, 32)
TEAL_DEEP = (20, 46, 54)
TEAL = (44, 92, 94)
GOLD = (226, 158, 58)
BUTTER = (243, 196, 96)
CREAM = (246, 232, 198)
RUST = (186, 92, 44)
BRICK = (140, 56, 36)
AVOCADO = (128, 130, 68)
PAPER = (238, 214, 170)
NIGHT = (22, 40, 44)


def sample_palette(path):
    """A tiny, honest palette report — used to keep the score/grade in key."""
    im = Image.open(path).convert("RGB").resize((64, 48))
    q = im.quantize(colors=8, method=Image.MEDIANCUT).convert("RGB")
    cols = q.getcolors(64 * 48)
    cols.sort(reverse=True)
    return [c for _, c in cols]


def tint_texture(shape, base, amount=0.06, seed=3):
    """Low-frequency ink unevenness for overlay layers."""
    rng = np.random.default_rng(seed)
    h, w = shape
    small = rng.random((max(2, h // 24), max(2, w // 24))).astype(np.float32)
    n = np.asarray(
        Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), dtype=np.float32
    ) / 255.0
    arr = np.array(base, dtype=np.float32)[None, None, :] * (1 + (n[..., None] - 0.5) * 2 * amount)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def text_layer(w, h, s, fontname, size, fill, pos, anchor="mm", stroke=0, stroke_fill=None, tracking=0, alpha=255):
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    from PIL import ImageDraw

    d = ImageDraw.Draw(layer)
    f = font(fontname, size)
    if tracking:
        total = sum(d.textlength(c, font=f) for c in s) + tracking * (len(s) - 1)
        x = pos[0] - total / 2 if anchor[0] == "m" else (pos[0] - total if anchor[0] == "r" else pos[0])
        for c in s:
            d.text((x, pos[1]), c, font=f, fill=(*fill, alpha), anchor="l" + anchor[1], stroke_width=stroke, stroke_fill=(*stroke_fill, alpha) if stroke_fill else None)
            x += d.textlength(c, font=f) + tracking
    else:
        d.text(pos, s, font=f, fill=(*fill, alpha), anchor=anchor, stroke_width=stroke, stroke_fill=(*stroke_fill, alpha) if stroke_fill else None)
    return layer


def paste_alpha(base: Image.Image, layer: Image.Image, alpha=1.0):
    if alpha >= 1.0:
        base.alpha_composite(layer)
        return base
    if alpha <= 0:
        return base
    l = layer.copy()
    a = l.getchannel("A").point(lambda v: int(v * alpha))
    l.putalpha(a)
    base.alpha_composite(l)
    return base
