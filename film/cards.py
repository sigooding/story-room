"""Title and end cards, screen-printed to match the plates."""

from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from engine.studio import Studio, font, blob
from style import (
    INK, TEAL_DEEP, TEAL, GOLD, BUTTER, CREAM, RUST, BRICK, AVOCADO, PAPER, ease, ease_out, clamp01,
)

W, H = 1280, 960

CARD_STUDIO = Studio(W, H, pal={
    "paper": PAPER, "cream": CREAM, "butter": BUTTER, "gold": GOLD, "rust": RUST,
    "brick": BRICK, "jar": (150, 140, 96), "avocado": AVOCADO, "moss": (96, 110, 64),
    "pine": (48, 84, 66), "teal": TEAL, "lagoon": TEAL_DEEP, "midnight": (26, 48, 58),
    "ink": INK, "plum": (92, 56, 70), "rose": (206, 118, 92), "skin": (226, 176, 130),
    "skin-shade": (196, 132, 96),
}, seed=1974, register=0.9)


def _rock(w, h, seed=3):
    img, d = CARD_STUDIO.base_image()
    # a warm band of sky, a low sun, and a dark rock silhouette at the foot
    d.rectangle([0, 0, w, int(h * 0.62)], fill=BUTTER)
    d.rectangle([0, int(h * 0.62), w, int(h * 0.70)], fill=GOLD)
    d.rectangle([0, int(h * 0.70), w, h], fill=TEAL_DEEP)
    # sun
    cx, cy, r = w * 0.5, h * 0.435, h * 0.155
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RUST)
    d.ellipse([cx - r * 0.86, cy - r * 0.86, cx + r * 0.86, cy + r * 0.86], fill=GOLD)
    # rings
    for i, (k, col) in enumerate(((1.35, BUTTER), (1.55, GOLD))):
        d.ellipse([cx - r * k, cy - r * k, cx + r * k, cy + r * k], outline=col, width=6)
    # clouds: three flat bars
    rng = random.Random(seed)
    for i in range(5):
        y = h * (0.12 + i * 0.075)
        x = rng.uniform(-w * 0.2, w * 0.4)
        L = rng.uniform(w * 0.3, w * 0.6)
        d.rounded_rectangle([x, y, x + L, y + h * 0.028], radius=h * 0.014, fill=RUST)
    # sea dashes
    for i in range(14):
        y = h * (0.72 + i * 0.018)
        x = rng.uniform(0, w)
        L = rng.uniform(w * 0.02, w * 0.10)
        d.rounded_rectangle([x, y, x + L, y + 5], radius=3, fill=TEAL)
    # dark rock at bottom, shaped
    pts = [(-40, h)]
    for i in range(11):
        x = -40 + (w + 80) * i / 10
        y = h * (0.905 + 0.035 * math.sin(i * 1.7 + 0.4))
        pts.append((x, y))
    pts.append((w + 40, h))
    d.polygon(pts, fill=INK)
    return img


def title_card(progress: float) -> Image.Image:
    """The opening title, revealed in beats."""
    img = _rock(W, H)
    d = ImageDraw.Draw(img)
    p = clamp01(progress)

    # --- small line above ------------------------------------------------
    if p > 0.06:
        f = font("special-elite", 26)
        d.text((W * 0.5, H * 0.155), "a lantern pictures short", font=f, fill=INK, anchor="mm")

    # --- main title, two lines with a screen-print offset shadow ---------
    f1 = font("shrikhand", 150)
    f2 = font("shrikhand", 208)
    a1 = ease((p - 0.10) / 0.16)
    a2 = ease((p - 0.20) / 0.16)
    if a1 > 0:
        y = H * 0.275 + (1 - a1) * 26
        d.text((W * 0.5 + 8, y + 10), "THE LANTERN", font=f1, fill=RUST, anchor="mm")
        d.text((W * 0.5, y), "THE LANTERN", font=f1, fill=INK, anchor="mm")
        d.text((W * 0.5 - 1, y - 1), "THE LANTERN", font=f1, fill=CREAM, anchor="mm", stroke_width=3, stroke_fill=INK)
    if a2 > 0:
        y = H * 0.545 + (1 - a2) * 30
        d.text((W * 0.5 + 9, y + 12), "KEEPER", font=f2, fill=RUST, anchor="mm")
        d.text((W * 0.5, y), "KEEPER", font=f2, fill=CREAM, anchor="mm", stroke_width=9, stroke_fill=INK)
        d.text((W * 0.5 - 2, y - 2), "KEEPER", font=f2, fill=CREAM, anchor="mm", stroke_width=3, stroke_fill=BUTTER)

    # --- rule + credit line --------------------------------------------
    if p > 0.36:
        a = ease((p - 0.36) / 0.12)
        y = H * 0.205
        d.line([(W * 0.5 - 260 * a, y), (W * 0.5 + 260 * a, y)], fill=INK, width=4)
        f = font("special-elite", 27)
        d.text((W * 0.5, H * 0.80), "in which a light is handed on,", font=f, fill=CREAM, anchor="mm")
        d.text((W * 0.5, H * 0.845), "and lost, and answered", font=f, fill=BUTTER, anchor="mm")

    # --- registration marks -------------------------------------------
    for x, y, sx, sy in ((52, 52, 1, 1), (W - 52, 52, -1, 1), (52, H - 52, 1, -1), (W - 52, H - 52, -1, -1)):
        d.line([(x, y), (x + 30 * sx, y)], fill=CREAM, width=3)
        d.line([(x, y), (x, y + 30 * sy)], fill=CREAM, width=3)
        d.ellipse([x - 6, y - 6, x + 6, y + 6], outline=CREAM, width=3)
    return img


def end_card(progress: float) -> Image.Image:
    img, d = CARD_STUDIO.base_image()
    # deep ink field with a small returning sun
    d.rectangle([0, 0, W, H], fill=INK)
    img, d = (img, ImageDraw.Draw(img))
    p = clamp01(progress)
    cx, cy, r = W * 0.5, H * 0.30, H * 0.085
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD)
    d.ellipse([cx - r * 0.82, cy - r * 0.82, cx + r * 0.82, cy + r * 0.82], fill=BUTTER)
    for i in range(16):
        a = i * math.tau / 16
        d.line([(cx + math.cos(a) * r * 1.35, cy + math.sin(a) * r * 1.35),
                (cx + math.cos(a) * r * 1.7, cy + math.sin(a) * r * 1.7)], fill=RUST, width=5)
    # sea line
    d.rectangle([0, int(H * 0.47), W, H], fill=TEAL_DEEP)
    for i in range(12):
        y = H * (0.485 + i * 0.016)
        L = W * (0.10 + 0.05 * math.sin(i * 1.9))
        d.rounded_rectangle([cx - L / 2, y, cx + L / 2, y + 5], radius=3, fill=TEAL)

    a = ease((p - 0.10) / 0.22)
    if a > 0:
        f = font("shrikhand", 74)
        y = H * 0.63
        d.text((cx + 5, y + 7), "for the ones", font=f, fill=RUST, anchor="mm")
        d.text((cx, y), "for the ones", font=f, fill=CREAM, anchor="mm", stroke_width=4, stroke_fill=INK)
        d.text((cx + 5, y + 92), "who keep the light", font=f, fill=RUST, anchor="mm")
        d.text((cx, y + 85), "who keep the light", font=f, fill=BUTTER, anchor="mm", stroke_width=4, stroke_fill=INK)
    if p > 0.42:
        f = font("special-elite", 25)
        d.text((cx, H * 0.865), "the lantern keeper", font=f, fill=(168, 176, 150), anchor="mm")
        d.text((cx, H * 0.905), "a lantern pictures production", font=f, fill=(120, 132, 116), anchor="mm")
    return img
