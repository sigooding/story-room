"""THE WAR OF THE WORLDS — palette, textures and small drawing helpers.

A 1974-style screen-printed short: six flat inks on unbleached stock, misregistered,
halftoned, and pushed a stop in the lab. Everything here is deliberately cheap to
composite per frame: pre-generated grain banks, a fixed dot screen, one vignette.
"""

from __future__ import annotations

import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "assets", "fonts")

W, H = 918, 690          # 4:3 delivery
FPS = 24

# --- the six inks -----------------------------------------------------------
INK        = (23, 21, 18)
INK_SOFT   = (38, 36, 30)
AVOCADO    = (74, 90, 51)
OLIVE      = (96, 108, 62)
TEAL       = (18, 48, 56)
TEAL_MID   = (34, 74, 84)
COLD       = (86, 112, 122)
MUSTARD    = (224, 168, 60)
OCHRE      = (201, 136, 54)
RUST       = (168, 70, 42)
BRICK      = (124, 48, 34)
CREAM      = (242, 227, 194)
BONE       = (207, 214, 200)
PAPER      = (226, 205, 168)

PAL = {
    "ink": INK, "ink_soft": INK_SOFT, "avocado": AVOCADO, "olive": OLIVE,
    "teal": TEAL, "teal_mid": TEAL_MID, "cold": COLD, "mustard": MUSTARD,
    "ochre": OCHRE, "rust": RUST, "brick": BRICK, "cream": CREAM,
    "bone": BONE, "paper": PAPER,
}


# --- maths ------------------------------------------------------------------

def clamp01(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def ease(t: float) -> float:
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def ease_in(t: float) -> float:
    t = clamp01(t)
    return t * t * t


def ease_out(t: float) -> float:
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t: float) -> float:
    t = clamp01(t)
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def lerp(a, b, t):
    return a + (b - a) * t


def pulse(t, period, phase=0.0):
    return 0.5 + 0.5 * math.sin(t * math.tau / period + phase)


def ramp(t, t0, t1):
    """0 before t0, 1 after t1, eased between."""
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return ease((t - t0) / (t1 - t0))


# --- textures, built once ---------------------------------------------------

class Mattes:
    """Grain bank, dot screen, vignette and blotches for one frame size."""

    def __init__(self, w: int = W, h: int = H, seed: int = 1974):
        self.w, self.h = w, h
        self.seed = seed
        rng = np.random.default_rng(seed)

        # eight re-used grain fields: fine + clumped
        self.grain = []
        for i in range(8):
            fine = rng.standard_normal((h, w)).astype(np.float32)
            small = rng.standard_normal((max(2, h // 5), max(2, w // 5))).astype(np.float32)
            clump = np.asarray(
                Image.fromarray(((small.clip(-3, 3) + 3) / 6 * 255).astype(np.uint8), "L")
                .resize((w, h), Image.BICUBIC), dtype=np.float32
            ) / 255.0 - 0.5
            self.grain.append((fine, clump.astype(np.float32)))

        # vignette: the lamp falling off the corners
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        nx = (xx - w / 2) / (w / 2)
        ny = (yy - h / 2) / (h / 2)
        r = np.sqrt(nx * nx + ny * ny) / math.sqrt(2)
        self.vignette = np.clip(1.0 - 0.62 * r ** 1.45, 0, 1).astype(np.float32)[..., None]

        # a fixed 3-phase dot screen (44 lpi at this size), gentle
        pitch = max(3, int(round(w / 300)))
        gy, gx = np.mgrid[0:pitch * 4, 0:pitch * 4].astype(np.float32)
        du = (gx % pitch) - pitch / 2
        dv = (gy % pitch) - pitch / 2
        tile = np.clip(1.0 - np.sqrt(du * du + dv * dv) / (pitch * 0.62), 0, 1) ** 0.7
        th = np.tile(tile, (h // (pitch * 4) + 1, w // (pitch * 4) + 1))[:h, :w]
        self.screen = (1.0 - th * 0.085).astype(np.float32)[..., None]

        # low-frequency ink unevenness (press drift)
        small = rng.random((max(2, h // 26), max(2, w // 26))).astype(np.float32)
        blot = np.asarray(
            Image.fromarray((small * 255).astype(np.uint8), "L").resize((w, h), Image.BICUBIC),
            dtype=np.float32,
        ) / 255.0
        self.blotch = (0.965 + 0.07 * blot).astype(np.float32)[..., None]

        # static dust positions per frame are generated on the fly (cheap)

    def grain_frame(self, i: int, amount: float) -> np.ndarray:
        fine, clump = self.grain[i % len(self.grain)]
        return ((fine * 5.2 + clump * 16.0) * amount)[..., None]


_MATTES: dict[tuple[int, int], Mattes] = {}


def mattes() -> Mattes:
    key = (W, H)
    if key not in _MATTES:
        _MATTES[key] = Mattes(W, H)
    return _MATTES[key]


# --- text -------------------------------------------------------------------

_font_cache = {}


def font(name: str, size: int):
    from PIL import ImageFont

    key = (name, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(os.path.join(FONT_DIR, name + ".ttf"), size)
    return _font_cache[key]


def text_layer(s, fontname, size, fill, pos, anchor="mm", tracking=0.0, alpha=255):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = font(fontname, size)
    if tracking:
        total = sum(d.textlength(c, font=f) for c in s) + tracking * (len(s) - 1)
        x = pos[0] - total / 2
        for c in s:
            d.text((x, pos[1]), c, font=f, fill=(*fill, alpha), anchor="l" + anchor[1])
            x += d.textlength(c, font=f) + tracking
    else:
        d.text(pos, s, font=f, fill=(*fill, alpha), anchor=anchor)
    return layer


def wrap(d, s: str, f, max_w: float):
    words = s.split()
    lines, cur = [], ""
    for wd in words:
        test = (cur + " " + wd).strip()
        if d.textlength(test, font=f) <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def caption_arrays(text: str, *, size=27, colour=CREAM, max_w=0.70, y=0.845,
                   slab=(20, 40, 46), slant=0.0) -> tuple[np.ndarray, np.ndarray]:
    """A letterpress slab with a caption, returned as RGB + alpha arrays.

    Built once per shot and then blitted per frame with a varying alpha, which
    keeps the per-frame cost to a couple of multiplications.
    """
    f = font("special-elite", size)
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    lines = [] if "\n" in text else wrap(probe, text, f, W * max_w)
    if "\n" in text:
        lines = [l for l in text.split("\n")]
    # balance the lines so a caption reads as a printed label, not a ragged block
    if len(lines) > 1:
        words = text.split()
        best = lines
        best_cost = 1e9
        n = len(lines)
        for bump in range(-W // 2, W // 2, 6):
            tryw = W * max_w + bump
            trial = wrap(probe, text, f, tryw)
            if len(trial) != n:
                continue
            widths = [probe.textlength(l, font=f) for l in trial]
            cost = max(widths) - min(widths) + 40 * (len(trial) - n)
            if cost < best_cost:
                best_cost, best = cost, trial
        lines = best
    lh = int(size * 1.30)
    tw = max(probe.textlength(l, font=f) for l in lines)
    pad_x, pad_y = int(size * 0.96), int(size * 0.56)
    box_w = int(tw + pad_x * 2)
    box_h = lh * len(lines) + pad_y * 2

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    bx0 = (W - box_w) / 2
    by0 = H * y - box_h / 2
    d.rectangle([bx0, by0, bx0 + box_w, by0 + box_h], fill=(*slab, 232))
    # a gold rule along the top edge, like a stamped label
    d.line([(bx0 + 8, by0 + 3), (bx0 + box_w - 8, by0 + 3)], fill=(*MUSTARD, 210), width=max(1, int(2 * size / 27)))
    for i, line in enumerate(lines):
        d.text((W / 2, by0 + pad_y + lh * i + lh / 2), line, font=f,
               fill=(*colour, 248), anchor="mm")
    rgba = np.asarray(layer, dtype=np.float32)
    return rgba[..., :3], rgba[..., 3:4] / 255.0


def title_block(lines, *, fontname="shrikhand", size, colour, shadow, pos,
                offset=(6, -5), tracking=0.0, shadow_colour=None):
    """A two-pass print: shadow pass then ink pass, for posters."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = text_layer(lines, fontname, size, shadow_colour or shadow,
                    (pos[0] + offset[0], pos[1] + offset[1]), tracking=tracking)
    layer = Image.alpha_composite(layer, sh)
    layer = Image.alpha_composite(layer, text_layer(lines, fontname, size, colour, pos, tracking=tracking))
    return layer


def screen(base: Image.Image, light: Image.Image) -> Image.Image:
    """Add light to an image without washing the blacks — a print 'screen' pass."""
    from PIL import ImageChops

    return ImageChops.screen(base, light)


def static_field(seed: int, w: int = W, h: int = H, gain=1.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = rng.random((h, w)).astype(np.float32)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8), "L"), dtype=np.float32) / 255.0
    return np.clip(n ** 1.6 * 255 * gain, 0, 255).astype(np.uint8)
