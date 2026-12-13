"""Shared drawing helpers: easing, palettes, shapes, text, and the print pass."""

from __future__ import annotations

import functools
import math
import os
import random
from typing import Iterable, Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONT_DIR = os.path.join(ROOT, "assets", "fonts")

# ---------------------------------------------------------------------------
# Palettes: 1970s screen-print inks. Muted harvest golds, avocados, rusts.
# ---------------------------------------------------------------------------

PALETTES: dict[str, dict[str, tuple[int, int, int]]] = {
    # The default "warm stock" look: sun-faded paper and harvest inks.
    "sun": {
        "paper": (243, 226, 191),
        "cream": (250, 242, 220),
        "butter": (241, 198, 92),
        "gold": (222, 158, 48),
        "rust": (184, 86, 42),
        "brick": (146, 54, 38),
        "jar": (122, 116, 72),
        "avocado": (142, 148, 74),
        "moss": (86, 104, 62),
        "pine": (48, 78, 62),
        "teal": (56, 116, 112),
        "lagoon": (34, 84, 92),
        "midnight": (30, 46, 60),
        "ink": (38, 34, 30),
        "plum": (94, 52, 76),
        "rose": (204, 112, 96),
        "skin": (226, 176, 130),
        "skin-shade": (196, 132, 96),
    },
    # Dusk version for night/underwater beats.
    "dusk": {
        "paper": (222, 198, 166),
        "cream": (236, 220, 190),
        "butter": (228, 172, 78),
        "gold": (198, 132, 44),
        "rust": (162, 70, 40),
        "brick": (120, 44, 36),
        "jar": (96, 92, 60),
        "avocado": (112, 122, 64),
        "moss": (66, 84, 54),
        "pine": (34, 62, 54),
        "teal": (44, 96, 98),
        "lagoon": (26, 68, 78),
        "midnight": (22, 36, 50),
        "ink": (30, 28, 26),
        "plum": (78, 42, 66),
        "rose": (186, 94, 84),
        "skin": (206, 156, 118),
        "skin-shade": (172, 112, 84),
    },
}


def palette(name: str) -> dict[str, tuple[int, int, int]]:
    return dict(PALETTES[name])


# ---------------------------------------------------------------------------
# Easing
# ---------------------------------------------------------------------------


def clamp01(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def ease(t: float) -> float:
    """Smoothstep."""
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


def spring(t: float, freq: float = 3.0, damp: float = 5.0) -> float:
    """A little overshoot, the way limited animation pops."""
    t = clamp01(t)
    return 1 - math.exp(-damp * t) * math.cos(freq * math.pi * t)


def mix(
    a: Sequence[float], b: Sequence[float], t: float
) -> tuple[float, float, float]:
    t = clamp01(t)
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))  # type: ignore[return-value]


def hexc(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# Fonts
# ---------------------------------------------------------------------------

_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    key = (name, size)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(
            os.path.join(FONT_DIR, name + ".ttf"), size
        )
    return _FONT_CACHE[key]


def text_width(d: ImageDraw.ImageDraw, s: str, f: ImageFont.FreeTypeFont) -> float:
    return d.textlength(s, font=f)


def fit_font(
    d: ImageDraw.ImageDraw, s: str, name: str, target_w: float, start: int = 400
) -> ImageFont.FreeTypeFont:
    """Largest size of a font that keeps `s` at/below target_w."""
    size = start
    while size > 8:
        f = font(name, size)
        if d.textlength(s, font=f) <= target_w:
            return f
        size -= max(1, size // 30)
    return font(name, 8)


# ---------------------------------------------------------------------------
# Shapes
# ---------------------------------------------------------------------------


def rrect(
    d: ImageDraw.ImageDraw,
    box: Sequence[float],
    r: float,
    fill=None,
    outline=None,
    width: int = 0,
):
    d.rounded_rectangle(tuple(float(v) for v in box), radius=r, fill=fill, outline=outline, width=width)


def ellipse(d: ImageDraw.ImageDraw, cx, cy, rx, ry, fill=None, outline=None, width=0):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill, outline=outline, width=width)


def poly(d: ImageDraw.ImageDraw, pts: Iterable[Sequence[float]], fill=None, outline=None, width=0):
    d.polygon([tuple(float(v) for v in p) for p in pts], fill=fill, outline=outline, width=width)


def line(d: ImageDraw.ImageDraw, pts: Iterable[Sequence[float]], fill, width=4, joint="curve"):
    d.line([tuple(float(v) for v in p) for p in pts], fill=fill, width=width, joint=joint)


def arc_sun(
    d: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    r: float,
    fill,
    *,
    start_deg: float = 200,
    end_deg: float = 340,
    thickness: int = 18,
    n: int = 72,
):
    """A thick banded arc, drawn as a polygon ring (Pillow arcs are thin/ugly)."""
    pts_out = []
    pts_in = []
    for i in range(n + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / n)
        pts_out.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
        pts_in.append(
            (cx + math.cos(a) * (r - thickness), cy + math.sin(a) * (r - thickness))
        )
    poly(d, pts_out + pts_in[::-1], fill=fill)


def star(
    d: ImageDraw.ImageDraw, cx, cy, r_out, r_in, points=5, fill=None, outline=None, width=0, rot=-90
):
    pts = []
    for i in range(points * 2):
        a = math.radians(rot + i * 180 / points)
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    poly(d, pts, fill=fill, outline=outline, width=width)


def blob(
    d: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    seed: int,
    wobble: float = 0.12,
    lobes: int = 7,
    fill=None,
    outline=None,
    width: int = 0,
):
    """A lumpy organic shape — used for hilltops, clouds, foliage, dust."""
    rng = random.Random(seed)
    pts = []
    n = 96
    phase = [rng.uniform(0, math.tau) for _ in range(4)]
    for i in range(n):
        a = math.tau * i / n
        k = 1.0
        for j, ph in enumerate(phase):
            k += wobble / (j + 1) * math.sin((j + 1) * lobes * a + ph)
        pts.append((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k))
    poly(d, pts, fill=fill, outline=outline, width=width)


def ribbon(
    d: ImageDraw.ImageDraw,
    spine: Sequence[Sequence[float]],
    width: float,
    fill,
    taper: bool = True,
):
    """A tapered brush ribbon along a spine polyline."""
    if len(spine) < 2:
        return
    left, right = [], []
    n = len(spine)
    for i, p in enumerate(spine):
        if i == 0:
            a = spine[1]
            b = p
        elif i == n - 1:
            a = p
            b = spine[-2]
        else:
            a = spine[i - 1]
            b = spine[i + 1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        u = i / (n - 1)
        w = width * (0.55 + 0.45 * math.sin(math.pi * u) ** 0.5) if taper else width
        left.append((p[0] + nx * w / 2, p[1] + ny * w / 2))
        right.append((p[0] - nx * w / 2, p[1] - ny * w / 2))
    poly(d, left + right[::-1], fill=fill)


def text(
    d: ImageDraw.ImageDraw,
    xy,
    s: str,
    f: ImageFont.FreeTypeFont,
    fill,
    anchor="la",
    stroke_width=0,
    stroke_fill=None,
    spacing: float = 0,
):
    if spacing:
        # Manual letter-spacing (Pillow has no tracking control).
        total = sum(d.textlength(c, font=f) for c in s) + spacing * (len(s) - 1)
        x, y = xy
        if anchor.startswith("m") or anchor.startswith("c"):
            x -= total / 2
        elif anchor.startswith("r"):
            x -= total
        for c in s:
            d.text((x, y), c, font=f, fill=fill, anchor=anchor[0] + "a" if len(anchor) == 1 else anchor, stroke_width=stroke_width, stroke_fill=stroke_fill)
            x += d.textlength(c, font=f) + spacing
        return
    d.text(tuple(xy), s, font=f, fill=fill, anchor=anchor, stroke_width=stroke_width, stroke_fill=stroke_fill)


def outline_text(
    d: ImageDraw.ImageDraw,
    xy,
    s: str,
    f: ImageFont.FreeTypeFont,
    fill,
    outline,
    ow: int = 6,
    anchor="mm",
    offset=(0, 0),
):
    d.text(
        (xy[0] + offset[0], xy[1] + offset[1]),
        s,
        font=f,
        fill=fill,
        anchor=anchor,
        stroke_width=ow,
        stroke_fill=outline,
    )


# ---------------------------------------------------------------------------
# Textures, generated once
# ---------------------------------------------------------------------------


def _noise(shape, seed, scale=1.0, smooth=0.0) -> np.ndarray:
    """Cheap value noise from a small random array, upsampled."""
    rng = np.random.default_rng(seed)
    h, w = shape
    sw, sh = max(2, int(w * scale)), max(2, int(h * scale))
    small = rng.random((sh, sw)).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8), "L").resize((w, h), Image.BICUBIC)
    if smooth:
        img = img.filter(ImageFilter.GaussianBlur(smooth))
    return np.asarray(img, dtype=np.float32) / 255.0


def _make_grain(shape, seed=7) -> np.ndarray:
    h, w = shape
    n = _noise(shape, seed, scale=0.75) - 0.5
    n2 = _noise(shape, seed + 1, scale=0.25, smooth=1.2) - 0.5
    return (n * 0.7 + n2 * 0.3)


def _make_stains(shape, pal, seed=11) -> Image.Image:
    """Low-frequency blotchy stains — the uneven ink of a screen print."""
    h, w = shape
    n = _noise(shape, seed, scale=0.02, smooth=8)
    n = (n - n.min()) / (n.max() - n.min() + 1e-6)
    stronger = 0.55 + 0.45 * n
    base = np.array(pal["paper"], dtype=np.float32)
    arr = base[None, None, :] * stronger[:, :, None]
    # warm the mid stains toward gold
    warm = np.array(pal["gold"], dtype=np.float32)
    m = ((n - 0.55).clip(0, 1) / 0.45)[:, :, None] * 0.10
    arr = arr * (1 - m) + warm[None, None, :] * m
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def _make_halftone(shape, pitch=5, angle=32, strength=0.07) -> np.ndarray:
    """A tiled dot screen; returns a luminance multiplier around 1.0."""
    h, w = shape
    pitch = max(3, pitch)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle)
    u = xx * math.cos(a) + yy * math.sin(a)
    v = -xx * math.sin(a) + yy * math.cos(a)
    du = (u % pitch) - pitch / 2
    dv = (v % pitch) - pitch / 2
    r = np.sqrt(du * du + dv * dv) / (pitch / 2)
    dots = np.clip(1.0 - r, 0, 1) ** 0.6
    return 1.0 - dots * strength


def _make_vignette(shape, strength=0.55, power=1.6) -> np.ndarray:
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w / 2) / (w / 2)
    ny = (yy - h / 2) / (h / 2)
    r = np.sqrt(nx * nx + ny * ny) / math.sqrt(2)
    v = 1.0 - strength * (r**power)
    return v.clip(0, 1)


def _make_paper_fibers(shape, pal, seed=23) -> Image.Image:
    """Fine fiber streaks in the stock."""
    h, w = shape
    rng = np.random.default_rng(seed)
    small = rng.random((max(2, h // 3), max(2, w // 3))).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8), "L").resize((w, h), Image.BICUBIC)
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    a = (np.asarray(img, dtype=np.float32) / 255.0 - 0.5) * 0.05
    base = np.array(pal["paper"], dtype=np.float32)
    arr = base[None, None, :] * (1 + a)[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def _make_hair(shape, pal, seed=31) -> tuple[np.ndarray | None, int]:
    """A single gate hair, as a thin alpha mask, if the seed wants one."""
    h, w = shape
    rng = random.Random(seed)
    n = int(w * h / (9_000_000))
    if rng.random() > 0.45 or n == 0:
        return None, 0
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    x = rng.randint(int(w * 0.1), int(w * 0.9))
    y = rng.randint(int(h * 0.6), int(h * 0.9))
    pts = [(x, y)]
    for _ in range(rng.randint(4, 9)):
        x += rng.randint(-int(w * 0.08), int(w * 0.08))
        y -= rng.randint(int(h * 0.03), int(h * 0.12))
        pts.append((x, y))
    d.line(pts, fill=255, width=max(1, int(w / 700)), joint="curve")
    return np.asarray(mask, dtype=np.float32) / 255.0, int(w / 520)


def _make_dust(shape, seed=41) -> np.ndarray:
    h, w = shape
    rng = np.random.default_rng(seed)
    m = np.zeros((h, w), dtype=np.float32)
    count = max(4, int(w * h / 260_000))
    xs = rng.integers(0, w, count)
    ys = rng.integers(0, h, count)
    m[ys, xs] = rng.uniform(0.35, 1.0, count)
    m = np.asarray(
        Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)),
        dtype=np.float32,
    ) / 255.0
    return m


# ---------------------------------------------------------------------------
# The studio
# ---------------------------------------------------------------------------


class Studio:
    """Draws scenes onto a w×h WPA (4:3) canvas and applies the print pass."""

    def __init__(
        self,
        w: int = 1280,
        h: int = 960,
        *,
        fps: int = 24,
        pal: str | dict = "sun",
        grain: float = 1.0,
        weave: float = 1.0,
        register: float = 1.0,
        vignette: float = 1.0,
        halftone: float = 1.0,
        gate: bool = True,
        seed: int = 1974,
    ):
        self.w, self.h = w, h
        self.fps = fps
        self.pal = pal if isinstance(pal, dict) else palette(pal)
        self.grain_amt = grain
        self.weave_amt = weave
        self.register_amt = register
        self.vig_amt = vignette
        self.half_amt = halftone
        self.gate = gate
        self.seed = seed

        shape = (h, w)
        self.paper = _make_paper_fibers(shape, self.pal).convert("RGB")
        self.stains = _make_stains(shape, self.pal)
        self.base = Image.blend(self.paper, self.stains, 0.6)
        self.vig = _make_vignette(shape, 0.5 * vignette)
        self.half = _make_halftone(shape, pitch=max(3, w // 330), strength=0.035 * halftone)
        self.dust = _make_dust(shape)

        self._grain_cache: dict[int, tuple[np.ndarray, np.ndarray]] = {}
        self._halftone_alpha: Image.Image | None = None
        self._halo_cache: dict[int, Image.Image] = {}
        self.hair: np.ndarray | None = None
        self.hair_w = 0

    # -- canvases ----------------------------------------------------------

    def new_layer(self, color: tuple[int, int, int]) -> tuple[Image.Image, ImageDraw.ImageDraw]:
        img = Image.new("RGB", (self.w, self.h), color)
        return img, ImageDraw.Draw(img)

    def blank(self) -> tuple[Image.Image, ImageDraw.ImageDraw]:
        """A fresh, unpainted sheet (white) for ink passes."""
        return self.new_layer(self.pal["paper"])

    def base_image(self) -> tuple[Image.Image, ImageDraw.ImageDraw]:
        img = self.base.copy()
        return img, ImageDraw.Draw(img)

    # -- print pass --------------------------------------------------------

    def _grain_frames(self, seed: int) -> tuple[np.ndarray, np.ndarray]:
        if seed not in self._grain_cache:
            h, w = self.h, self.w
            self._grain_cache[seed] = (
                _noise((h, w), seed * 17 + 3, scale=0.18),
                _noise((h, w), seed * 31 + 11, scale=0.06, smooth=1.4),
            )
            if len(self._grain_cache) > 10:
                self._grain_cache.pop(next(iter(self._grain_cache)))
        return self._grain_cache[seed]

    def print_pass(
        self,
        scene: Image.Image,
        *,
        paper_feather: int = 30,
        misreg: tuple[float, float] = (0.0, 0.0),
        grain: float = 1.0,
        frame_seed: int = 0,
        halftone: float = 1.0,
        opacity: float = 1.0,
        ghost: tuple[float, float] = (2.2, -1.6),
        ink_bleed: float = 0.0,
    ) -> Image.Image:
        """Composite the painted scene onto stock with misregistration,
        halftone, grain, vignette, dust, and gate weave."""
        w, h = self.w, self.h
        rng = random.Random(frame_seed * 7919 + self.seed)

        scene = scene.convert("RGB")

        # Feather the painted area onto bare paper (screen-print edge).
        if paper_feather > 0:
            mask = Image.new("L", (w, h), 0)
            md = ImageDraw.Draw(mask)
            fx, fy = paper_feather, paper_feather
            md.rectangle([fx, fy, w - fx, h - fy], fill=255)
            mask = mask.filter(ImageFilter.GaussianBlur(paper_feather * 0.7))
            # wobble the feather a little
            jitter = Image.new("L", (w, h), 0)
            jd = ImageDraw.Draw(jitter)
            for i in range(0, w, 24):
                jd.line(
                    [(i + rng.uniform(-6, 6), 0), (i + rng.uniform(-9, 9), h)],
                    fill=rng.randint(0, 70),
                    width=10,
                )
            jitter = jitter.filter(ImageFilter.GaussianBlur(9))
            mask = Image.eval(mask, lambda v: v).point(lambda v: v)
            m = np.clip(
                np.asarray(mask, dtype=np.float32) / 255.0
                - (np.asarray(jitter, dtype=np.float32) / 255.0) * 0.25,
                0,
                1,
            )[:, :, None]
            base = np.asarray(self.base, dtype=np.float32)
            sc = np.asarray(scene, dtype=np.float32)
            comp = base * (1 - m) + sc * m
            out = Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8), "RGB")
        else:
            out = scene

        if opacity < 1.0:
            out = Image.blend(Image.new("RGB", (w, h), self.pal["paper"]), out, opacity)

        # --- misregistration: shift channel pairs then blend a soft ghost ---
        reg = self.register_amt
        mx = (misreg[0] + rng.uniform(-1.2, 1.2)) * reg
        my = (misreg[1] + rng.uniform(-1.2, 1.2)) * reg
        arr = np.asarray(out, dtype=np.float32)
        r = np.roll(arr[:, :, 0], (int(round(my)), int(round(mx))), axis=(0, 1))
        b = np.roll(arr[:, :, 2], (int(round(-my * 0.8)), int(round(-mx * 0.8))), axis=(0, 1))
        out = Image.fromarray(np.clip(np.dstack([r, arr[:, :, 1], b]), 0, 255).astype(np.uint8), "RGB")

        # ink bleed: a blurred, lightened duplicate pulled a few px off
        if ink_bleed > 0:
            gh = out.filter(ImageFilter.GaussianBlur(ink_bleed))
            out = Image.blend(out, gh, 0.28)
            arr = np.asarray(out, dtype=np.float32)
            g = np.asarray(
                Image.fromarray(
                    (np.clip(np.asarray(out.filter(ImageFilter.GaussianBlur(1.4)), dtype=np.float32) * 0.7 + 60, 0, 255)).astype(np.uint8)
                ),
                dtype=np.float32,
            )
            gx, gy = ghost
            g = np.roll(g, (int(gy), int(gx)), axis=(0, 1))
            out = Image.fromarray(
                np.clip(arr * 0.86 + g * 0.14, 0, 255).astype(np.uint8), "RGB"
            )

        arr = np.asarray(out, dtype=np.float32)

        # --- halftone: applied strongest where ink is mid-tone ------------
        if self.half_amt > 0 and halftone > 0:
            half = self.half[..., None]
            k = 0.35 + 0.65 * halftone
            arr = arr * (1 - (1 - half) * k)

        # --- gate weave ----------------------------------------------------
        wx = rng.uniform(-1.25, 1.25) * self.weave_amt
        wy = rng.uniform(-0.9, 0.9) * self.weave_amt
        if abs(wx) > 0.05 or abs(wy) > 0.05:
            out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").transform(
                (w, h),
                Image.AFFINE,
                (1, 0, -wx, 0, 1, -wy),
                resample=Image.BICUBIC,
                fillcolor=self.pal["paper"],
            )
            arr = np.asarray(out, dtype=np.float32)

        # --- grain ---------------------------------------------------------
        g_hi, g_lo = self._grain_frames(frame_seed)
        gr = (g_hi - 0.5) * 11.0 + (g_lo - 0.5) * 6.0
        arr = arr + gr[..., None] * (1.6 * self.grain_amt * grain)
        # fine luma grain
        fine = _noise((h, w), frame_seed * 13 + 5, scale=0.5) - 0.5
        arr = arr + fine[..., None] * 7.5 * self.grain_amt * grain

        # --- vignette ------------------------------------------------------
        arr = arr * (self.vig**1.0)[..., None]

        # --- flicker (photochemical exposure wobble) -----------------------
        flick = 1.0 + math.sin(frame_seed * 0.9) * 0.004 + rng.uniform(-0.012, 0.012)
        arr = arr * flick

        # --- dust + hair ---------------------------------------------------
        d = self.dust.copy()
        if rng.random() < 0.10:
            hh, hw = h, w
            cx = rng.randint(int(w * 0.2), int(w * 0.8))
            cy = rng.randint(int(h * 0.3), int(h * 0.8))
            d[max(0, cy - 12) : cy + 12, max(0, cx - 12) : cx + 12] = np.maximum(
                d[max(0, cy - 12) : cy + 12, max(0, cx - 12) : cx + 12], 0.9
            )
        arr = arr * (1 - d[..., None] * 0.55) + 28 * d[..., None] * 0.3
        if self.hair is not None and rng.random() < 0.55:
            arr = arr * (1 - self.hair[..., None] * 0.55)

        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")

    def cold_open(self, frame_seed: int, alpha: float) -> Image.Image:
        """A white-hot splice before the picture settles."""
        img = Image.new("RGB", (self.w, self.h), (248, 246, 236))
        d = ImageDraw.Draw(img)
        rng = random.Random(frame_seed)
        for _ in range(18):
            y = rng.randint(0, self.h)
            d.line(
                [(0, y), (self.w, y)],
                fill=(rng.randint(210, 250),) * 3,
                width=rng.randint(1, 4),
            )
        return Image.blend(img, self.base, 1 - alpha)
