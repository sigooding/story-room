"""Animated light, weather, and grain layers composited over the plates."""

from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from style import clamp01, ease, ease_in_out, pulse

# Plate × named glow centres in *frame* coordinates (0..1).
# Positions were read off the generated plates; each entry is (x, y, radius, strength).
GLOWS = {
    "09_bedroom": {
        "lantern": (0.136, 0.585, 0.075, 1.00),
        "window_beam": (0.760, 0.275, 0.070, 0.45),
    },
    "01_cliff": {
        "lantern": (0.442, 0.321, 0.078, 1.00),
        "lighthouse": (0.704, 0.284, 0.070, 0.55),
        "sun": (0.836, 0.302, 0.230, 0.30),
    },
    "02_lantern": {
        "lantern": (0.795, 0.420, 0.185, 1.00),
    },
    "03_walk": {
        "lantern": (0.309, 0.447, 0.034, 1.00),
        "sun": (0.815, 0.345, 0.180, 0.28),
    },
    "10_lighthouse": {
        "lantern": (0.726, 0.372, 0.065, 1.00),
        "moon": (0.372, 0.248, 0.030, 0.30),
    },
    "11_beam": {
        "lantern": (0.693, 0.545, 0.060, 1.00),
        "lens": (0.335, 0.505, 0.150, 0.45),
    },
    "12_ship": {
        "beam": (0.640, 0.470, 0.200, 0.28),
    },
    "04_storm": {
        "lantern": (0.430, 0.320, 0.065, 1.00),
        "lighthouse": (0.700, 0.375, 0.020, 0.40),
    },
    "05_dark": {
        "lamp": (0.312, 0.135, 0.032, 0.30),
    },
    "06_whale": {
        # the warm patch inside the whale, read off the plate's own grid
        "heart": (0.458, 0.530, 0.090, 0.34),
    },
    "07_town": {
        "lighthouse": (0.886, 0.300, 0.028, 1.00),
        "harbour": (0.300, 0.560, 0.380, 0.26),
    },
    "08_dawn": {
        "lantern": (0.268, 0.640, 0.038, 1.00),
        "sun": (0.735, 0.340, 0.215, 0.55),
    },
}

# Glow intensities that shouldn't flicker like a flame
STEADY = {"sun", "sun_disc", "lighthouse", "harbour", "window_beam", "moon", "lens", "beam"}


def glow_layer(w, h, x, y, r, color, strength, softness=1.0):
    """A radial falloff, drawn small and upscaled (cheap + smooth)."""
    lw = max(8, int(w * 0.25))
    lh = max(8, int(h * 0.25))
    cx, cy, rr = x * lw, y * lh, r * lw
    yy, xx = np.mgrid[0:lh, 0:lw].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / max(1.0, rr)
    fall = np.clip(1 - d, 0, 1) ** (2.2 * softness)
    a = (fall * strength * 255).astype(np.uint8)
    layer = Image.new("RGBA", (lw, lh), (*color, 0))
    layer.putalpha(Image.fromarray(a, "L"))
    return layer.resize((w, h), Image.BILINEAR)


def apply_glows(frame: Image.Image, plate_id: str, t: float, local: float, phase: float = 0.0):
    """Warm, breathing light where the story says there is light."""
    w, h = frame.size
    out = frame.convert("RGBA")
    specs = GLOWS.get(plate_id)
    if not specs:
        return out
    rng = random.Random(int(t * 24) + 17)
    for name, (x, y, r, strength) in specs.items():
        if name in STEADY:
            if name == "lighthouse":
                flick = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * 1.05 + phase))
            elif name == "beam":
                flick = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(t * 1.2 + phase))
            elif name == "moon":
                flick = 0.92 + 0.08 * math.sin(t * 0.7)
            elif name == "harbour":
                flick = 0.94 + 0.06 * math.sin(t * 1.7 + phase)
            else:
                flick = 0.97 + 0.03 * math.sin(t * 0.95 + phase)
        elif name == "heart":
            flick = 0.86 + 0.14 * math.sin(t * 1.55)
        elif name == "lamp":
            flick = 0.85 + 0.15 * math.sin(t * 1.4)
        else:
            # a real flame: a little irregular, never strobing
            flick = 0.90 + 0.10 * math.sin(t * 7.1 + phase) + rng.uniform(-0.03, 0.03)
        soft = 2.4 if r > 0.12 else 1.65
        gain = 1.0 if r <= 0.12 else 0.62
        out = Image.alpha_composite(out, glow_layer(w, h, x, y, r, (255, 206, 112), strength * flick * gain, softness=soft))
        core = strength * flick * (0.5 if r <= 0.12 else 0.20)
        out = Image.alpha_composite(out, glow_layer(w, h, x, y, r * 0.34, (255, 246, 214), core, softness=1.9))
    return out


# ---------------------------------------------------------------------------
# Weather
# ---------------------------------------------------------------------------


def rain(frame: Image.Image, t: float, amount=1.0, seed=5):
    """Angled rain: flat stripes, wiped in the print register."""
    w, h = frame.size
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rng = random.Random(seed)
    n = int(90 * amount)
    for i in range(n):
        base_x = rng.uniform(-0.3, 1.2)
        speed = rng.uniform(1.6, 2.6)
        length = rng.uniform(0.10, 0.24)
        x = ((base_x + t * speed * 0.16) % 1.5) * w
        y = ((rng.uniform(0, 1) + t * speed) % 1.2 - 0.1) * h
        x2 = x - w * 0.10
        y2 = y + h * length
        a = rng.randint(70, 150)
        d.line([(x, y), (x2, y2)], fill=(236, 226, 196, a), width=rng.choice([2, 2, 3]))
    lay = lay.filter(ImageFilter.GaussianBlur(0.4))
    out = frame.convert("RGBA")
    out = Image.alpha_composite(out, lay)
    return out


def lightning(frame: Image.Image, strength: float, seed=11):
    """A flat bolt + a whole-frame flash."""
    w, h = frame.size
    out = frame.convert("RGBA")
    if strength <= 0:
        return out
    rng = random.Random(seed)
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x, y = rng.uniform(w * 0.62, w * 0.86), h * 0.03
    pts = [(x, y)]
    for i in range(9):
        x += rng.uniform(-w * 0.035, w * 0.045)
        y += h * rng.uniform(0.045, 0.085)
        pts.append((x, y))
    d.line(pts, fill=(250, 244, 214, int(230 * strength)), width=max(2, int(w * 0.0026)), joint="curve")
    d.line(pts[3:], fill=(250, 244, 214, int(150 * strength)), width=max(1, int(w * 0.0015)))
    glow = lay.filter(ImageFilter.GaussianBlur(w * 0.012))
    out = Image.alpha_composite(out, glow)
    out = Image.alpha_composite(out, lay)
    flash = Image.new("RGBA", (w, h), (252, 246, 220, int(46 * strength)))
    return Image.alpha_composite(out, flash)


def wind(frame: Image.Image, t: float, amount=1.0, seed=7):
    """Long pale streaks travelling right-to-left."""
    w, h = frame.size
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rng = random.Random(seed)
    for i in range(int(26 * amount)):
        y = rng.uniform(0, h)
        L = rng.uniform(0.18, 0.5) * w
        speed = rng.uniform(1.2, 2.6)
        x = ((rng.uniform(0, 1) - t * speed * 0.22) % 1.4) * w - w * 0.2
        a = rng.randint(40, 95)
        d.line([(x, y), (x + L, y - L * 0.13)], fill=(240, 230, 200, a), width=rng.choice([2, 3]))
    return Image.alpha_composite(frame.convert("RGBA"), lay.filter(ImageFilter.GaussianBlur(1.2)))


def sea_glitter(frame: Image.Image, y0, y1, t, intensity=0.7, seed=9):
    """Small bright dashes on the water, animated."""
    w, h = frame.size
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rng = random.Random(seed)
    for i in range(70):
        x = rng.uniform(0, w)
        y = rng.uniform(y0, y1)
        v = ((t * rng.uniform(0.6, 1.5) + rng.uniform(0, 1)) % 1.0)
        a = int(120 * intensity * (1 - abs(v - 0.5) * 2) ** 2)
        if a <= 4:
            continue
        L = rng.uniform(0.008, 0.035) * w
        d.line([(x, y), (x + L, y)], fill=(255, 236, 176, a), width=rng.choice([1, 2]))
    return Image.alpha_composite(frame.convert("RGBA"), lay)


def fireflies(frame: Image.Image, t: float, region, n=26, seed=13, colour=(255, 226, 140)):
    """For the whale: embers rising off the water."""
    w, h = frame.size
    x0, y0, x1, y1 = region
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rng = random.Random(seed)
    for i in range(n):
        bx = rng.uniform(x0, x1)
        by = rng.uniform(y0, y1)
        rise = (t * rng.uniform(0.04, 0.11) + rng.uniform(0, 1)) % 1.0
        y = by - rise * h * 0.5
        x = bx + math.sin(t * 1.3 + i) * w * 0.008
        a = int(200 * (1 - rise) ** 1.6)
        if a <= 3:
            continue
        r = max(1.0, w * 0.0022)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(*colour, a))
        d.ellipse([x - r * 2.4, y - r * 2.4, x + r * 2.4, y + r * 2.4], fill=(*colour, int(a * 0.20)))
    return Image.alpha_composite(frame.convert("RGBA"), lay)


def sun_halo_rings(frame: Image.Image, x, y, r, t):
    w, h = frame.size
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i in range(3):
        rr = r * (1 + 0.10 * i) + math.sin(t * 0.7 + i) * w * 0.004
        a = 34 - i * 9
        d.ellipse([x * w - rr, y * h - rr, x * w + rr, y * h + rr], outline=(255, 224, 150, a), width=max(2, int(w * 0.003)))
    return Image.alpha_composite(frame.convert("RGBA"), lay)


def halo_behind(frame: Image.Image, x, y, r, colour=(255, 214, 130), strength=0.5):
    """A soft halo *behind* is impossible post-composite, so this is a gentle
    multiply-safe additive veil — used sparingly."""
    w, h = frame.size
    g = glow_layer(w, h, x, y, r, colour, strength, softness=1.3)
    return Image.alpha_composite(frame.convert("RGBA"), g)


def window_blink(frame: Image.Image, plate_id: str, local: float, t: float):
    """A handful of lit windows going on, one after another."""
    if plate_id == "07_town":
        windows = [
            (0.045, 0.395), (0.100, 0.365), (0.155, 0.425), (0.075, 0.470),
            (0.170, 0.500), (0.225, 0.445), (0.270, 0.505), (0.330, 0.465),
            (0.395, 0.430), (0.455, 0.475), (0.120, 0.545), (0.300, 0.565),
        ]
        # only the ones with a dark window drawn in the plate will look right
        order = sorted(range(len(windows)), key=lambda i: windows[i][0])
    else:
        return frame
    out = frame.convert("RGBA")
    for k, i in enumerate(order):
        t_on = 0.35 + k * 0.22
        if local < t_on:
            continue
        v = clamp01((local - t_on) / 0.25)
        x, y = windows[i]
        out = Image.alpha_composite(out, glow_layer(out.size[0], out.size[1], x, y, 0.022, (255, 214, 132), 0.95 * v, softness=1.1))
    return out
