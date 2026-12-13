"""NUMBER FOUR WITH A BULLET — inks, stock, easing, type.

The other two films in this directory are 1974 screen prints: avocado,
mustard, heavy ink on unbleached paper. This one is 1965, which is a
different trade entirely — four-colour offset lithography on coated
stock, Eastmancolor night-for-night, and a poster department that had
just discovered hot magenta.

Everything here is deterministic. Textures are built once and cached.
"""

from __future__ import annotations

import functools
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FILM = os.path.dirname(HERE)
FONT_DIRS = (os.path.join(HERE, "assets", "fonts"), os.path.join(FILM, "assets", "fonts"))

W, H = 1152, 864
FPS = 24

# ---------------------------------------------------------------------------
# The 1965 ink set. Sampled off the plates, then pulled toward the four
# process inks so the misregistration pass has something honest to separate.
# ---------------------------------------------------------------------------

STOCK = (242, 235, 220)      # coated off-white
CREAM = (247, 240, 219)
MOON = (234, 231, 205)
BONE = (214, 210, 188)

GOLD = (216, 164, 56)        # the corn, lit
BRONZE = (166, 110, 44)      # the corn, unlit
HUSK = (196, 152, 74)
AMBER = (244, 188, 96)       # dial glass, jukebox

PINK = (230, 72, 138)        # the dress. One accent, used sparingly.
ROSE = (240, 148, 176)

CHROME = (178, 194, 204)
TEAL = (38, 106, 114)
PETROL = (22, 66, 88)
NAVY = (18, 40, 68)
NIGHT = (11, 24, 44)
INK = (16, 16, 22)

SHOOT = (124, 178, 80)       # new corn, May
DAWN = (198, 158, 158)       # the morning of the combine
SLATE = (96, 110, 130)

PALETTE = dict(
    stock=STOCK, cream=CREAM, moon=MOON, bone=BONE, gold=GOLD, bronze=BRONZE,
    husk=HUSK, amber=AMBER, pink=PINK, rose=ROSE, chrome=CHROME, teal=TEAL,
    petrol=PETROL, navy=NAVY, night=NIGHT, ink=INK, shoot=SHOOT, dawn=DAWN,
    slate=SLATE,
)


def set_size(w: int, h: int) -> None:
    """Switch the working canvas; drops every cached matte."""
    global W, H
    if (w, h) == (W, H):
        return
    W, H = w, h
    mattes.cache_clear()


# ---------------------------------------------------------------------------
# Easing
# ---------------------------------------------------------------------------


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


def mixc(a, b, t):
    t = clamp01(t)
    return tuple(int(round(lerp(a[i], b[i], t))) for i in range(3))


def ramp(t, t0, t1):
    """0 before t0, 1 after t1, smooth between."""
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    return ease((t - t0) / (t1 - t0))


def pulse(t, period, phase=0.0):
    return 0.5 + 0.5 * math.sin(2 * math.pi * (t / period + phase))


# ---------------------------------------------------------------------------
# Textures, built once
# ---------------------------------------------------------------------------


def _value_noise(shape, seed, scale=1.0, smooth=0.0) -> np.ndarray:
    h, w = shape
    rng = np.random.default_rng(seed)
    sh, sw = max(2, int(h * scale)), max(2, int(w * scale))
    base = rng.random((sh, sw), dtype=np.float32)
    img = Image.fromarray((base * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
    if smooth:
        img = img.filter(ImageFilter.GaussianBlur(smooth))
    return np.asarray(img, dtype=np.float32) / 255.0


def _screen(shape, pitch: float, angle_deg: float) -> np.ndarray:
    """One process screen: a rotated dot lattice, 0..1."""
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle_deg)
    u = xx * math.cos(a) - yy * math.sin(a)
    v = xx * math.sin(a) + yy * math.cos(a)
    k = 2 * math.pi / pitch
    d = (np.sin(u * k) * np.sin(v * k) + 1.0) * 0.5
    return d.astype(np.float32)


class Mattes:
    """Everything that does not change between frames."""

    def __init__(self, w: int, h: int, seed: int = 1965):
        self.w, self.h = w, h
        shape = (h, w)
        pitch = max(3.0, w / 300.0)

        # Four process screens at the classic offset angles.
        self.screen_c = _screen(shape, pitch, 15.0)
        self.screen_m = _screen(shape, pitch, 75.0)
        self.screen_y = _screen(shape, pitch, 0.0)
        self.screen_k = _screen(shape, pitch, 45.0)

        # Coated stock: much smoother than the 1974 films' rag paper.
        fib = _value_noise(shape, seed + 3, scale=0.55, smooth=0.6)
        self.stock = np.clip(0.985 + (fib - 0.5) * 0.045, 0, 2).astype(np.float32)

        # Press blotches — ink density wandering across the sheet.
        blot = _value_noise(shape, seed + 11, scale=0.035, smooth=7.0)
        self.blotch = np.clip(0.97 + (blot - 0.5) * 0.08, 0, 2).astype(np.float32)

        # Vignette: a 1965 spherical lens, gentler than the 1974 ones.
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        nx = (xx - w / 2) / (w / 2)
        ny = (yy - h / 2) / (h / 2)
        r = np.sqrt(nx * nx + ny * ny) / math.sqrt(2)
        self.vignette = np.clip(1.0 - 0.34 * r**2.1, 0, 1).astype(np.float32)

        # Dust specks on the gate.
        rng = np.random.default_rng(seed + 41)
        dust = np.zeros(shape, dtype=np.float32)
        for _ in range(170):
            x, y = rng.integers(0, w), rng.integers(0, h)
            rr = int(rng.integers(1, 3))
            dust[max(0, y - rr):y + rr, max(0, x - rr):x + rr] = rng.uniform(0.4, 1.0)
        self.dust = np.asarray(
            Image.fromarray((dust * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5)),
            dtype=np.float32,
        ) / 255.0

        self._grain: dict[int, np.ndarray] = {}

    def grain(self, i: int) -> np.ndarray:
        """Two octaves of animated grain, cached on a short ring."""
        k = i % 16
        if k not in self._grain:
            a = _value_noise((self.h, self.w), 7000 + k * 13, scale=0.42)
            b = _value_noise((self.h, self.w), 9000 + k * 29, scale=0.11, smooth=1.1)
            self._grain[k] = ((a - 0.5) * 0.62 + (b - 0.5) * 0.38).astype(np.float32)
        return self._grain[k]


@functools.lru_cache(maxsize=2)
def _mattes(w: int, h: int) -> Mattes:
    return Mattes(w, h)


def mattes() -> Mattes:
    return _mattes(W, H)


mattes.cache_clear = _mattes.cache_clear  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Type
# ---------------------------------------------------------------------------


@functools.lru_cache(maxsize=64)
def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for d in FONT_DIRS:
        p = os.path.join(d, f"{name}.ttf")
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def text_w(d: ImageDraw.ImageDraw, s: str, f) -> float:
    return d.textbbox((0, 0), s, font=f)[2]


def wrap(d: ImageDraw.ImageDraw, s: str, f, max_w: float) -> list[str]:
    words, lines, cur = s.split(), [], ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if text_w(d, trial, f) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def tracked(d: ImageDraw.ImageDraw, xy, s: str, f, fill, tracking=0.0, anchor_centre=True):
    """Draw text with letter-spacing. Pillow has no tracking of its own."""
    x, y = xy
    widths = [text_w(d, ch, f) for ch in s]
    total = sum(widths) + tracking * max(0, len(s) - 1)
    if anchor_centre:
        x -= total / 2
    for ch, cw in zip(s, widths):
        d.text((x, y), ch, font=f, fill=fill, anchor="lm")
        x += cw + tracking
    return total
