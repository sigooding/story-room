"""NUMBER FOUR WITH A BULLET — light, weather, and the press.

Two kinds of thing live here. The first is light: headlamps, moonlight, a
flashlight used as a baton, a radio dial, a jukebox, a television, the work
lamps on a combine. The second is the press itself — four-colour offset
lithography, 1965, run slightly out of register by a tired machine.

The signature effect is `rings`: the corn's singing, drawn the way a 1965
poster department would have drawn sound, as flat concentric arcs.
"""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import cornstyle as cs
from cornstyle import clamp01, ease, mattes

# ---------------------------------------------------------------------------
# Primitives
# ---------------------------------------------------------------------------

_RADIAL: dict[tuple[int, float], np.ndarray] = {}

_GRID: dict[tuple[int, int], tuple[np.ndarray, np.ndarray]] = {}


def _grid(h: int, w: int):
    """Row/column coordinate planes, cached per canvas size.

    rings() and beam() rebuilt these on every frame; at 1152x864 that is two
    4 MB allocations per effect per frame. They are handed out read-only --
    every use is arithmetic that returns a fresh array.
    """
    key = (h, w)
    g = _GRID.get(key)
    if g is None:
        ys, xs = np.mgrid[0:h, 0:w]
        ys = ys.astype(np.float32)
        xs = xs.astype(np.float32)
        ys.setflags(write=False)
        xs.setflags(write=False)
        g = _GRID[key] = (ys, xs)
    return g


def _radial(size: int, softness: float = 1.7) -> np.ndarray:
    """A normalised radial falloff, cached by size."""
    key = (size, softness)
    if key not in _RADIAL:
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
        c = (size - 1) / 2
        r = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / c
        _RADIAL[key] = np.clip(1.0 - r, 0, 1) ** softness
        if len(_RADIAL) > 48:
            _RADIAL.pop(next(iter(_RADIAL)))
    return _RADIAL[key]


def _add_patch(arr: np.ndarray, patch: np.ndarray, cx: int, cy: int, colour, strength: float):
    """Additively composite a single-channel patch centred on (cx, cy)."""
    ph, pw = patch.shape
    h, w = arr.shape[:2]
    x0, y0 = cx - pw // 2, cy - ph // 2
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(w, x0 + pw), min(h, y0 + ph)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    sub = patch[sy0:sy0 + (dy1 - dy0), sx0:sx0 + (dx1 - dx0)][:, :, None]
    col = np.array(colour, dtype=np.float32)[None, None, :]
    arr[dy0:dy1, dx0:dx1] += sub * col * strength


def glow(frame: Image.Image, x: float, y: float, radius: float, colour, strength: float,
         softness: float = 1.7) -> Image.Image:
    """A soft additive lamp. x, y and radius are frame fractions of width."""
    w, h = frame.size
    size = max(8, int(radius * w * 2))
    size = min(size, max(w, h) * 2)
    arr = np.asarray(frame, dtype=np.float32)
    # _add_patch already scales by `colour`, which is a 0-255 tuple, so the
    # strength goes in as-is; multiplying by 255 here clipped every lamp to a
    # flat white disc.
    _add_patch(arr, _radial(size, softness), int(x * w), int(y * h), colour, strength)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def bloom(frame: Image.Image, threshold: float = 0.80, strength: float = 0.5,
          blur: float = 14.0) -> Image.Image:
    """Eastmancolor halation: the brightest inks flare into their neighbours."""
    arr = np.asarray(frame, dtype=np.float32) / 255.0
    lum = arr @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    hot = np.clip((lum - threshold) / max(1e-5, 1 - threshold), 0, 1)
    hi = (arr * hot[..., None] * 255).astype(np.uint8)
    hi = np.asarray(Image.fromarray(hi, "RGB").filter(ImageFilter.GaussianBlur(blur)),
                    dtype=np.float32)
    out = arr * 255.0 + hi * strength
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


# ---------------------------------------------------------------------------
# Lamps
# ---------------------------------------------------------------------------


def headlamps(frame: Image.Image, t: float, lamps, strength: float = 1.0,
              colour=cs.CREAM, flicker: float = 0.012) -> Image.Image:
    """Sealed-beam headlights. `lamps` is [(x, y, radius), ...] in fractions."""
    if not lamps:
        return frame
    # A 1964 generator at idle: a slow wander, not a flutter.
    wob = 1.0 + flicker * (math.sin(t * 2.3) + 0.6 * math.sin(t * 5.7 + 1.1))
    for (x, y, r) in lamps:
        frame = glow(frame, x, y, r, colour, 0.62 * strength * wob, softness=2.0)
        frame = glow(frame, x, y, r * 0.34, (255, 253, 244), 0.50 * strength * wob, softness=2.6)
    return frame


def beam(frame: Image.Image, apex, angle_deg: float, spread_deg: float, length: float,
         strength: float = 0.5, colour=cs.CREAM, t: float = 0.0, jitter: float = 0.0,
         fade: float = 1.0) -> Image.Image:
    """A hard-edged cone of light — a flashlight, or a headlamp throw.

    apex is (x, y) in frame fractions; angle 0 points right, 90 points down.
    """
    if strength <= 0:
        return frame
    w, h = frame.size
    a = math.radians(angle_deg + jitter * math.sin(t * 3.1) * 6.0)
    half = math.radians(spread_deg) / 2
    ax, ay = apex[0] * w, apex[1] * h
    reach = length * w
    lay = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(lay)
    d.polygon(
        [(ax, ay),
         (ax + math.cos(a - half) * reach, ay + math.sin(a - half) * reach),
         (ax + math.cos(a) * reach * 1.06, ay + math.sin(a) * reach * 1.06),
         (ax + math.cos(a + half) * reach, ay + math.sin(a + half) * reach)],
        fill=255,
    )
    lay = lay.filter(ImageFilter.GaussianBlur(w * 0.016))
    m = np.asarray(lay, dtype=np.float32) / 255.0
    # fade along the throw so the cone dies out instead of ending
    yy, xx = _grid(h, w)
    dist = np.sqrt((xx - ax) ** 2 + (yy - ay) ** 2) / max(1.0, reach)
    m = m * np.clip(1.0 - dist * fade, 0, 1) ** 1.4
    arr = np.asarray(frame, dtype=np.float32)
    arr += m[..., None] * np.array(colour, dtype=np.float32)[None, None, :] * strength
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def dial(frame: Image.Image, x: float, y: float, w_frac: float, h_frac: float, t: float,
         strength: float = 0.5, colour=cs.AMBER) -> Image.Image:
    """The warm bar of a lit radio dial, breathing with the valves."""
    w, h = frame.size
    lay = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle(
        [(x - w_frac / 2) * w, (y - h_frac / 2) * h, (x + w_frac / 2) * w, (y + h_frac / 2) * h],
        radius=int(h_frac * h * 0.45), fill=255,
    )
    lay = lay.filter(ImageFilter.GaussianBlur(w * 0.012))
    m = np.asarray(lay, dtype=np.float32) / 255.0
    breath = 1.0 + 0.05 * math.sin(t * 1.7) + 0.02 * math.sin(t * 6.3)
    arr = np.asarray(frame, dtype=np.float32)
    arr += m[..., None] * np.array(colour, dtype=np.float32)[None, None, :] * strength * breath
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def television(frame: Image.Image, t: float, region, strength: float = 0.35,
               seed_base: int = 0) -> Image.Image:
    """Cathode flicker and a rolling scan bar inside a screen rectangle."""
    x0, y0, x1, y1 = region
    w, h = frame.size
    px0, py0, px1, py1 = int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)
    if px1 <= px0 or py1 <= py0:
        return frame
    arr = np.asarray(frame, dtype=np.float32)
    sub = arr[py0:py1, px0:px1]
    sh, sw = sub.shape[:2]

    rng = np.random.default_rng(int(t * cs.FPS) + seed_base)
    fl = 1.0 + 0.045 * math.sin(t * 11.0) + rng.uniform(-0.02, 0.02)
    sub *= fl

    yy = np.arange(sh, dtype=np.float32)
    scan = 0.94 + 0.06 * np.sin(yy * math.pi / 2.2)
    bar = np.exp(-(((yy / sh) - ((t * 0.21) % 1.0)) ** 2) / 0.0024) * 26.0
    sub *= scan[:, None, None]
    sub += bar[:, None, None] * strength
    arr[py0:py1, px0:px1] = sub
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


# ---------------------------------------------------------------------------
# The corn
# ---------------------------------------------------------------------------


def rings(frame: Image.Image, t: float, cx: float, cy: float, *, period: float = 2.6,
          count: int = 4, strength: float = 0.5, colour=cs.CREAM, rmax: float = 1.5,
          thickness: float = 0.030, squash: float = 0.42, phase: float = 0.0) -> Image.Image:
    """The song, drawn as flat concentric arcs spreading off the field.

    Four rings, because there are four parts. They are squashed vertically so
    they sit on the land like ripples rather than hanging in the air like a
    halo. This is the one effect the whole film is built around.
    """
    if strength <= 0:
        return frame
    w, h = frame.size
    yy, xx = _grid(h, w)
    dx = (xx - cx * w) / (w * 0.5)
    dy = (yy - cy * h) / (h * 0.5 * squash)
    r = np.sqrt(dx * dx + dy * dy)

    acc = np.zeros((h, w), dtype=np.float32)
    for i in range(count):
        # each part enters a beat after the one below it
        p = ((t / period) + phase - i / count) % 1.0
        rad = p * rmax
        if rad <= 0.001:
            continue
        band = np.exp(-((r - rad) ** 2) / (2 * thickness * thickness))
        # a voice fades as it travels, and the upper parts are quieter
        acc += band * (1.0 - p) ** 1.5 * (1.0 - 0.14 * i)

    arr = np.asarray(frame, dtype=np.float32)
    arr += acc[..., None] * np.array(colour, dtype=np.float32)[None, None, :] * strength
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def corn_breath(frame: Image.Image, t: float, region, amount: float = 1.0,
                wavelength: float = 0.21, speed: float = 0.55) -> Image.Image:
    """A standing wave shivered horizontally through the stalks.

    Not wind — wind moves in one direction. This is the field holding a note:
    the displacement is a standing wave, so the rows sway without travelling.
    """
    if amount <= 0:
        return frame
    x0, y0, x1, y1 = region
    w, h = frame.size
    px0, py0 = max(0, int(x0 * w)), max(0, int(y0 * h))
    px1, py1 = min(w, int(x1 * w)), min(h, int(y1 * h))
    if px1 - px0 < 4 or py1 - py0 < 4:
        return frame
    arr = np.asarray(frame, dtype=np.float32)
    sub = arr[py0:py1, px0:px1]
    sh, sw = sub.shape[:2]

    yy = np.arange(sh, dtype=np.float32) / sh
    # tops of the stalks move, the base does not
    gain = (1.0 - yy) ** 1.8
    k = 2 * math.pi / max(0.02, wavelength)
    shift = (np.sin(np.arange(sw, dtype=np.float32) / sw * k)[None, :]
             * np.sin(t * speed * 2 * math.pi)[()] * 3.1 * amount)
    shift = shift * gain[:, None]

    xi = np.clip(np.arange(sw, dtype=np.float32)[None, :] + shift, 0, sw - 1.001)
    x_lo = np.floor(xi).astype(np.int32)
    frac = (xi - x_lo)[..., None]
    rows = np.arange(sh)[:, None]
    out = sub[rows, x_lo] * (1 - frac) + sub[rows, np.minimum(x_lo + 1, sw - 1)] * frac
    arr[py0:py1, px0:px1] = out
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def motes(frame: Image.Image, t: float, region, n: int = 20, seed: int = 5,
          colour=cs.CREAM, strength: float = 0.45) -> Image.Image:
    """Dust and chaff drifting in a lamp beam."""
    x0, y0, x1, y1 = region
    w, h = frame.size
    rng = np.random.default_rng(seed)
    arr = np.asarray(frame, dtype=np.float32)
    for i in range(n):
        sx, sy = rng.random(), rng.random()
        sp = 0.016 + rng.random() * 0.05
        drift = 0.012 + rng.random() * 0.03
        px = x0 + ((sx + t * drift * 0.5) % 1.0) * (x1 - x0)
        py = y0 + ((sy - t * sp) % 1.0) * (y1 - y0)
        size = int(rng.integers(4, 11))
        a = (0.4 + 0.6 * abs(math.sin(t * (1.1 + i * 0.21) + i))) * strength
        _add_patch(arr, _radial(size, 1.4), int(px * w), int(py * h), colour, a)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


# ---------------------------------------------------------------------------
# The press
# ---------------------------------------------------------------------------


def litho_pass(frame: Image.Image, frame_no: int, *, misreg=(1.5, -1.1), grain: float = 1.0,
               weave: float = 1.0, dots: float = 1.0, dust: float = 1.0,
               seed: int = 1965) -> Image.Image:
    """Four-colour offset, 1965, on a press that wants servicing.

    Order matters and follows the real thing: separate, screen each ink at its
    own angle, lay them down slightly out of register, then the stock, the
    lens, the gate, and finally the lab.
    """
    m = mattes()
    w, h = frame.size
    rng = np.random.RandomState((frame_no * 7919 + seed) % (2**31 - 1))
    arr = np.asarray(frame, dtype=np.float32) / 255.0

    # --- separate to CMYK-ish ------------------------------------------------
    k = 1.0 - arr.max(axis=2)
    den = np.clip(1.0 - k, 1e-4, 1.0)
    c = (1.0 - arr[:, :, 0] - k) / den
    mg = (1.0 - arr[:, :, 1] - k) / den
    y = (1.0 - arr[:, :, 2] - k) / den
    c, mg, y, k = (np.clip(v, 0, 1) for v in (c, mg, y, k))

    # --- screen each ink -----------------------------------------------------
    if dots > 0:
        amt = 0.30 * dots
        c = c * (1 - amt) + c * m.screen_c * amt * 1.9
        mg = mg * (1 - amt) + mg * m.screen_m * amt * 1.9
        y = y * (1 - amt) + y * m.screen_y * amt * 1.9
        k = k * (1 - amt * 0.7) + k * m.screen_k * amt * 0.7 * 1.9
        c, mg, y, k = (np.clip(v, 0, 1) for v in (c, mg, y, k))

    # --- misregistration: each unit off by its own amount --------------------
    jx, jy = rng.uniform(-0.6, 0.6), rng.uniform(-0.5, 0.5)
    def off(v, dx, dy):
        return np.roll(v, (int(round(dy)), int(round(dx))), axis=(0, 1))
    mx, my = misreg
    c = off(c, mx + jx, my + jy)
    mg = off(mg, -mx * 0.75 + jx, my * 0.55 + jy)
    y = off(y, mx * 0.35 + jx, -my * 0.8 + jy)

    # --- recombine -----------------------------------------------------------
    inv_k = 1.0 - k
    r = (1.0 - np.clip(c, 0, 1)) * inv_k
    g = (1.0 - np.clip(mg, 0, 1)) * inv_k
    b = (1.0 - np.clip(y, 0, 1)) * inv_k
    out = np.dstack([r, g, b]) * 255.0

    # --- stock and press -----------------------------------------------------
    out *= (m.stock * m.blotch)[..., None]

    # --- gate weave ----------------------------------------------------------
    wx = rng.uniform(-1.1, 1.1) * weave
    wy = rng.uniform(-0.8, 0.8) * weave
    if abs(wx) > 0.04 or abs(wy) > 0.04:
        img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB").transform(
            (w, h), Image.AFFINE, (1, 0, -wx, 0, 1, -wy),
            resample=Image.BILINEAR, fillcolor=cs.STOCK,
        )
        out = np.asarray(img, dtype=np.float32)

    # --- grain ---------------------------------------------------------------
    if grain > 0:
        out += m.grain(frame_no)[..., None] * 15.0 * grain

    # --- lens ----------------------------------------------------------------
    out *= m.vignette[..., None]

    # --- photochemical exposure wobble --------------------------------------
    out *= 1.0 + 0.004 * math.sin(frame_no * 0.77) + rng.uniform(-0.009, 0.009)

    # --- gate dust -----------------------------------------------------------
    if dust > 0 and rng.rand() < 0.5:
        d = m.dust * dust
        out = out * (1 - d[..., None] * 0.45) + 230 * d[..., None] * 0.10

    # --- the lab: warm toe, cool shoulder, 1965 Eastmancolor -----------------
    n = np.clip(out / 255.0, 0, 1)
    n[:, :, 0] = np.clip(n[:, :, 0] * 1.030 + 0.012 * (1 - n[:, :, 0]), 0, 1)
    n[:, :, 2] = np.clip(n[:, :, 2] * 1.016 + 0.018 * n[:, :, 2] ** 2, 0, 1)
    n = np.clip((n - 0.5) * 1.055 + 0.5, 0, 1)
    return Image.fromarray((n * 255).astype(np.uint8), "RGB")
