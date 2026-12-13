"""THE WAR OF THE WORLDS — atmosphere passes: lamps, steam, smoke, the
projector beam, static and halation.

These are drawn per frame over the plate, never looped. They are additive light
(except steam, smoke and static), so they keep the printed blacks black.
"""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from plstyle import (
    W, H, clamp01, ease, ease_in_out, ramp, pulse,
    MUSTARD, OCHRE, CREAM, TEAL, RUST, BONE, INK,
    mattes, static_field,
)


# ---------------------------------------------------------------------------
# Light: cheap additive radial gradients, drawn at 1/6 size and upscaled
# ---------------------------------------------------------------------------

def _radial(r: float, soft: float = 1.6) -> Image.Image:
    """A soft white radial falloff mask at low resolution."""
    n = 64
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    c = (n - 1) / 2
    d = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / max(1.0, c)
    a = np.clip(1 - d, 0, 1) ** soft
    return Image.fromarray((a * 255).astype(np.uint8), "L")


_MASK_CACHE: dict[tuple[float, float], np.ndarray] = {}


def glow(frame: Image.Image, x: float, y: float, radius: float, colour, strength: float,
         soft: float = 1.6) -> Image.Image:
    """Screen a soft blob of light at (x, y) in frame fractions."""
    if strength <= 0.002 or radius <= 0:
        return frame
    h, w = frame.size[1], frame.size[0]
    r = int(radius * max(w, h))
    r = max(4, r)
    key = (round(radius, 4), round(soft, 2))
    size = (2 * r, 2 * r)
    ck = key + (r,)
    if ck not in _MASK_CACHE:
        _MASK_CACHE[ck] = np.asarray(
            _radial(radius, soft).resize(size, Image.BILINEAR), dtype=np.float32
        ) / 255.0
    mask = _MASK_CACHE[ck]

    body = mask[..., None] * (np.array(colour, dtype=np.float32)[None, None, :] * strength)
    lx, ly = int(round(x * w - r)), int(round(y * h - r))
    x0, y0 = max(0, lx), max(0, ly)
    x1, y1 = min(w, lx + 2 * r), min(h, ly + 2 * r)
    if x1 <= x0 or y1 <= y0:
        return frame
    sub = body[y0 - ly:y1 - ly, x0 - lx:x1 - lx]
    fa = np.asarray(frame, dtype=np.float32).copy()
    reg = fa[y0:y1, x0:x1]
    fa[y0:y1, x0:x1] = reg + sub - (reg * sub) / 255.0
    return Image.fromarray(np.clip(fa, 0, 255).astype(np.uint8), "RGB")


def vignette(frame: Image.Image, strength: float = 1.0) -> Image.Image:
    a = np.asarray(frame, dtype=np.float32)
    m = mattes()
    v = 1.0 - (1.0 - m.vignette) * strength
    if v.shape[:2] != a.shape[:2]:
        v = np.asarray(
            Image.fromarray(((v[..., 0] + 1) * 127.5).astype(np.uint8), "L")
            .resize((a.shape[1], a.shape[0]), Image.BILINEAR), dtype=np.float32
        ) / 127.5 - 1.0
        v = np.clip(v, 0, 1)[..., None]
    return Image.fromarray(np.clip(a * v, 0, 255).astype(np.uint8), "RGB")


# ---------------------------------------------------------------------------
# Weather
# ---------------------------------------------------------------------------

def rain(frame: Image.Image, t: float, amount: float = 1.0, slant: float = 0.18,
         length=(14, 34), seed: int = 7, region=(0.0, 0.0, 1.0, 1.0)) -> Image.Image:
    """Slanted printed rain streaks; positions are analytic in t so they scroll."""
    if amount <= 0.01:
        return frame
    n = int(210 * amount)
    layer = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = np.random.default_rng(seed)
    xs = rng.random(n)
    ys = rng.random(n)
    lens = rng.uniform(length[0], length[1], n) * 0.34
    spd = rng.uniform(0.65, 1.25, n)
    alphas = rng.uniform(28, 92, n) * min(1.0, amount)
    x0r, y0r, x1r, y1r = region
    for i in range(n):
        span = (y1r - y0r) * H * 2
        y = y0r * H * 2 + ((ys[i] * span + t * 760 * spd[i]) % span)
        x = x0r * W * 2 + xs[i] * (x1r - x0r) * W * 2 + slant * (y % 60)
        x2, y2 = x + slant * lens[i], y + lens[i]
        d.line([(x, y), (x2, y2)], fill=(*BONE, int(alphas[i])), width=2)
    layer = layer.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.35))
    out = frame.convert("RGBA")
    out.alpha_composite(layer)
    return out.convert("RGB")


def rain_puddle_shimmer(frame: Image.Image, t: float, x0, y0, x1, y1, amount=0.6) -> Image.Image:
    """Broken vertical reflections in standing water."""
    rng = np.random.default_rng(int(t * 12) + 3)
    n = int(30 * amount)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x = rng.uniform(x0, x1) * W
        y = rng.uniform(y0, y1) * H
        h = rng.uniform(2, 9)
        a = rng.uniform(40, 150)
        d.line([(x, y), (x, y + h)], fill=(*MUSTARD, int(a)), width=int(rng.integers(1, 3)))
    out = frame.convert("RGBA")
    out.alpha_composite(layer)
    return out.convert("RGB")


def searchlight_beams(frame: Image.Image, t: float, spec) -> Image.Image:
    """Wide soft beams sweeping the sky, as if from the ground beyond the frame.

    spec = list of dicts: {"pivot": (x, y), "len": 1.6, "spread": 0.10,
                           "angle": (deg0, deg1), "period": 22, "phase": 0,
                           "colour": (r,g,b), "strength": 0.5}
    """
    if not spec:
        return frame
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for s in spec:
        a0, a1 = s.get("angle", (-30, 10))
        per = s.get("period", 22)
        ph = s.get("phase", 0.0)
        ang = math.radians(a0 + (a1 - a0) * (0.5 + 0.5 * math.sin(t * math.tau / per + ph)))
        px, py = s["pivot"][0] * W, s["pivot"][1] * H
        L = s.get("len", 1.8) * max(W, H)
        spread = s.get("spread", 0.09)
        strength = s.get("strength", 0.55)
        # a few nested wedges for a soft edge
        for k, (sp, al) in enumerate(((spread, 0.12), (spread * 0.6, 0.18), (spread * 0.28, 0.25))):
            p1 = (px + math.cos(ang - sp) * L, py + math.sin(ang - sp) * L)
            p2 = (px + math.cos(ang + sp) * L, py + math.sin(ang + sp) * L)
            col = s.get("colour", MUSTARD)
            d.polygon([(px, py), p1, p2], fill=(*col, int(255 * al * strength)))
    layer = layer.filter(ImageFilter.GaussianBlur(9))
    # mask the top of the beam so it does not paint over the ground line
    out = ImageChops.screen(frame, layer.convert("RGB"))
    return out


def _glass_mask(mask) -> Image.Image:
    """Turn a ``mask`` rectangle into a soft L image at delivery size."""
    m = Image.new("L", (W, H), 0)
    x0, y0, x1, y1 = mask
    ImageDraw.Draw(m).rectangle([x0 * W, y0 * H, x1 * W, y1 * H], fill=255)
    return m.filter(ImageFilter.GaussianBlur(max(2.0, W * 0.004)))


def sweep_across(frame: Image.Image, t: float, band=(0.0, 0.22), period=17.0,
                 colour=MUSTARD, strength=0.35, phase=0.0, thickness=0.35,
                 mask=None) -> Image.Image:
    """A hard diagonal light band crossing the upper frame, like the ref plate.

    With ``mask`` (a normalised rectangle) the band is confined to it — the
    glare lands on glass, not on the wall the window is set into.
    """
    p = 0.5 + 0.5 * math.sin(t * math.tau / period + phase)
    x = -0.4 + 1.8 * p
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    y0, y1 = band[0] * H, band[1] * H
    wband = thickness * H
    pts = [(x * W, y0), (x * W + wband, y0), (x * W + wband, y1), (x * W, y1)]
    d.polygon(pts, fill=(*colour, int(255 * strength)))
    layer = layer.filter(ImageFilter.GaussianBlur(14))
    if mask is not None:
        layer.putalpha(ImageChops.multiply(layer.getchannel("A"), _glass_mask(mask)))
    # compositing before the screen matters: convert("RGB") would drop the alpha
    # and paint the band everywhere, which is exactly how the glare got onto walls
    flat = Image.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 255)), layer).convert("RGB")
    return ImageChops.screen(frame, flat)


def rotor_glints(frame: Image.Image, t: float, positions, colour=BONE, strength=0.5) -> Image.Image:
    """Thin flickering arcs where rotors catch the light."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i, (x, y, r) in enumerate(positions):
        ph = t * (7.4 + i) + i * 1.7
        for k in range(2):
            ang = ph + k * math.pi
            ex = x * W + math.cos(ang) * r * W
            ey = y * H + math.sin(ang) * r * W * 0.32
            d.ellipse([ex - 2, ey - 2, ex + 2, ey + 2], fill=(*colour, int(120 + 90 * strength)))
    layer = layer.filter(ImageFilter.GaussianBlur(1.2))
    out = frame.convert("RGBA")
    out.alpha_composite(layer)
    return out.convert("RGB")


def flicker_bulb(frame: Image.Image, x, y, radius, t, on: float = 1.0, colour=MUSTARD,
                 strength=0.9, core: float = 0.85, halo: float = 0.55) -> Image.Image:
    """A porch bulb with a live filament: mostly steady, occasionally not."""
    n = math.sin(t * 2.3) * 0.03 + math.sin(t * 11.7) * 0.02
    drop = 0.0
    # two brief drops per minute-ish, deterministic
    for c in (0.42, 0.66, 0.81):
        d = abs(((t * 0.031) % 1.0) - c)
        if d < 0.006:
            drop = 0.55
    k = on * (0.94 + n - drop)
    if k <= 0.02:
        return frame
    frame = glow(frame, x, y, radius * 1.9, colour, halo * k, soft=2.2)
    frame = glow(frame, x, y, radius * 0.42, CREAM, core * k, soft=1.4)
    return frame


def beacon(frame: Image.Image, x, y, t, period=3.0, strength=1.0) -> Image.Image:
    k = 0.5 + 0.5 * math.cos(t * math.tau / period)
    return glow(frame, x, y, 0.075, (255, 96, 70), 0.55 * strength * (0.35 + 0.65 * k), soft=2.4)



# ---------------------------------------------------------------------------
# The invasion: steam, smoke and the projector
# ---------------------------------------------------------------------------

def steam(frame: Image.Image, t: float, x: float, y: float, radius: float,
          amount: float = 1.0, colour=(222, 216, 202)) -> Image.Image:
    """Soft vapour rising from the cylinder's seams.

    The plumes are drawn at low alpha and blurred; they thicken near the
    source and dissipate as they climb. Nothing loops.
    """
    if amount <= 0.01 or radius <= 0:
        return frame
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = np.random.default_rng(17)
    n = int(30 * amount)
    for i in range(n):
        ph = (t * 0.16 + rng.random() * 0.7) % 1.0
        cx = x * W + math.sin(ph * 5.0 + i * 1.7) * radius * W * 0.45
        cy = y * H - ph * radius * H * 1.1
        r = (0.012 + ph * 0.055) * max(W, H) * (0.6 + rng.random() * 0.9)
        a = int(34 * (1.0 - ph) * amount)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*colour, a))
    layer = layer.filter(ImageFilter.GaussianBlur(9))
    out = frame.convert("RGBA")
    out.alpha_composite(layer)
    return out.convert("RGB")


def smoke(frame: Image.Image, t: float, x: float, y: float, spread: float,
          height: float, amount: float = 1.0) -> Image.Image:
    """A low, rolling bank of black smoke. Darkening, not tinting."""
    if amount <= 0.01 or spread <= 0 or height <= 0:
        return frame
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = np.random.default_rng(23)
    n = int(22 * amount)
    for i in range(n):
        ph = (t * 0.045 + rng.random() * 0.8) % 1.0
        cx = x * W + math.sin(ph * 4.0 + i * 1.3) * spread * W
        cy = y * H - ph * height * H
        r = (0.025 + ph * 0.075) * max(W, H) * (0.6 + rng.random() * 1.1)
        a = int(135 * (1.0 - ph) * amount)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(18, 16, 14, a))
    layer = layer.filter(ImageFilter.GaussianBlur(11))
    out = frame.convert("RGBA")
    out.alpha_composite(layer)
    return out.convert("RGB")


def heatray(frame: Image.Image, t: float, x0: float, y0: float,
            x1: float, y1: float, strength: float = 1.0,
            colour=(255, 250, 240)) -> Image.Image:
    """A thin additive beam, animated by a slow power flicker.

    The plate carries the beam itself; this pass adds a live, pulsing core so
    the weapon reads as powered rather than painted. It is deliberately
    narrow: a wide glow would flatten the print.
    """
    if strength <= 0.01:
        return frame
    flick = 0.86 + 0.08 * math.sin(t * 27.0) + 0.04 * math.sin(t * 91.0)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    p0 = (x0 * W, y0 * H)
    p1 = (x1 * W, y1 * H)
    for w, a in ((5, 10), (2, 34), (1, 96)):
        d.line([p0, p1], fill=(*colour, int(a * strength * flick)), width=max(1, int(w)))
    layer = layer.filter(ImageFilter.GaussianBlur(1.1))
    out = frame.convert("RGBA")
    out.alpha_composite(layer)
    return out.convert("RGB")



def tv_static(frame: Image.Image, t: float, amount: float = 0.35, seed_base=0) -> Image.Image:
    """Snow, for the carrier seams and the moment the tone drops."""
    if amount <= 0.01:
        return frame
    st = static_field(seed_base + int(t * 24), frame.size[0], frame.size[1], gain=1.0)
    a = np.asarray(frame, dtype=np.float32)
    stf = st.astype(np.float32)[..., None]
    mix = np.clip(a * (1 - amount) + stf * amount * 1.15, 0, 255)
    return Image.fromarray(mix.astype(np.uint8), "RGB")


def scan_scars(frame: Image.Image, t: float, amount=1.0) -> Image.Image:
    """Thin bright horizontal tears, as if the print were pulled through a gate."""
    if amount <= 0.01:
        return frame
    rng = np.random.default_rng(int(t * 24) * 3 + 11)
    if rng.random() > 0.22 * amount:
        return frame
    a = np.asarray(frame, dtype=np.float32).copy()
    for _ in range(int(rng.integers(1, 3))):
        y = int(rng.integers(0, H - 2))
        h = int(rng.integers(1, 3))
        a[y:y + h] = np.clip(a[y:y + h] * 1.0 + rng.uniform(18, 46), 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGB")


def dust_motes(frame: Image.Image, t: float, region, n=18, seed=5) -> Image.Image:
    x0, y0, x1, y1 = region
    rng = np.random.default_rng(seed)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(n):
        x = x0 * W + rng.random() * (x1 - x0) * W + math.sin(t * 0.7 + i) * 3
        y = y0 * H + ((rng.random() + t * 0.012 * (0.4 + rng.random())) % 1.0) * (y1 - y0) * H
        r = rng.uniform(0.6, 1.7)
        a = int(90 + 120 * (0.5 + 0.5 * math.sin(t * 2.0 + i * 1.3)))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*CREAM, a))
    out = frame.convert("RGBA")
    out.alpha_composite(layer)
    return out.convert("RGB")


# ---------------------------------------------------------------------------
# The lab: print pass + telecine
# ---------------------------------------------------------------------------

def print_pass(frame: Image.Image, frame_no: int, *, misreg=(1.4, -1.0), grain=1.0,
               weave=1.0, exposure=1.0, gate_hair=False, matte=0.0) -> Image.Image:
    """Misregistered pass, dot screen, grain, weave, exposure flicker and dust."""
    m = mattes()
    a = np.asarray(frame, dtype=np.float32)
    if (m.w, m.h) != (a.shape[1], a.shape[0]):
        from plstyle import Mattes
        m = Mattes(a.shape[1], a.shape[0])
        import plstyle as _p
        _p._MATTES[(a.shape[1], a.shape[0])] = m

    # channel misregistration (cheap roll, as the plates themselves are printed)
    if abs(misreg[0]) > 0.2 or abs(misreg[1]) > 0.2:
        mx = int(round(misreg[0]))
        my = int(round(misreg[1]))
        r = np.roll(a[:, :, 0], (my, mx), axis=(0, 1))
        b = np.roll(a[:, :, 2], (-my, -int(round(mx * 0.7))), axis=(0, 1))
        a = np.stack([r, a[:, :, 1], b], axis=2)

    a = a * m.blotch
    a = a * m.screen

    # grain: two bands, animated per frame
    a = a + m.grain_frame(frame_no // 2, 1.0 * grain)

    # exposure flicker and a gentle lab push (the 1974 16mm look)
    flick = 1.0 + math.sin(frame_no * 0.71) * 0.006 + math.sin(frame_no * 2.3) * 0.004
    a = a * (flick * exposure)
    # warm toe, cool shoulder: push the reds, hold the blues in the shadows
    a = a * np.array([1.035, 1.0, 0.965], dtype=np.float32)[None, None, :]
    a = a + 6.0 * (np.clip(a, 0, 255) / 255.0) ** 2  # slight lift in the highlights

    # gate weave: sub-pixel shift by a fraction of a pixel, accumulated as a jitter
    wx = math.sin(frame_no * 0.27) * 0.55 + math.sin(frame_no * 0.09 + 1.3) * 0.35
    wy = math.cos(frame_no * 0.21) * 0.45
    if abs(wx) > 0.15 or abs(wy) > 0.15:
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
        img = img.transform((W, H), Image.AFFINE, (1, 0, -wx * weave, 0, 1, -wy * weave),
                            resample=Image.BICUBIC, fillcolor=(20, 18, 14))
        a = np.asarray(img, dtype=np.float32)

    # dust: sparse, seeded per frame, more in the dark reels
    rng = np.random.default_rng(frame_no * 13 + 5)
    for _ in range(int(rng.integers(0, 4))):
        dx = int(rng.integers(0, W))
        dy = int(rng.integers(0, H))
        r = int(rng.integers(1, 3))
        a[max(0, dy - r):dy + r, max(0, dx - r):dx + r] *= rng.uniform(0.55, 0.85)

    if gate_hair:
        rng2 = np.random.default_rng(frame_no * 7 + 2)
        if rng2.random() < 0.35:
            hx = int(rng2.integers(int(W * 0.1), int(W * 0.9)))
            hy = int(rng2.integers(int(H * 0.55), int(H * 0.9)))
            img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
            d = ImageDraw.Draw(img)
            pts = [(hx, hy)]
            for _ in range(int(rng2.integers(3, 7))):
                hx += int(rng2.integers(-14, 14))
                hy -= int(rng2.integers(6, 22))
                pts.append((hx, hy))
            d.line(pts, fill=(12, 10, 8), width=1, joint="curve")
            a = np.asarray(img, dtype=np.float32)

    # film matte: crop a hair off the gate so the edge is a lit border, not a fill
    if matte > 0:
        mb = int(matte * H)
        a[:mb] *= 0.25
        a[-mb:] *= 0.25
        a[:, :int(matte * W * 0.6)] *= 0.5
        a[:, -int(matte * W * 0.6):] *= 0.5

    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")
