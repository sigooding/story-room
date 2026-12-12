"""Character construction for THE LANTERN KEEPER.

Figures are solid masks ("paper cuts") stamped as ink silhouettes with a
warm, directional rim. Only the hand is painted in full, because the hand
is where the story lives.
"""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


# ---------------------------------------------------------------------------
# Mask machinery
# ---------------------------------------------------------------------------


class Shape:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.mask = Image.new("L", (w, h), 0)
        self.d = ImageDraw.Draw(self.mask)

    def poly(self, pts):
        self.d.polygon([(float(x), float(y)) for x, y in pts], fill=255)
        return self

    def ellipse(self, box):
        self.d.ellipse([float(v) for v in box], fill=255)
        return self

    def circle(self, cx, cy, r):
        return self.ellipse([cx - r, cy - r, cx + r, cy + r])

    def capsule(self, pts, width):
        pts = [(float(x), float(y)) for x, y in pts]
        self.d.line(pts, fill=255, width=max(1, int(round(width))), joint="curve")
        for p in pts:
            self.circle(p[0], p[1], width / 2)
        return self

    def rrect(self, box, r):
        self.d.rounded_rectangle([float(v) for v in box], radius=r, fill=255)
        return self


def stamp(img, mask, color):
    img.paste(Image.new("RGB", img.size, color), (0, 0), mask)
    return img


def rim_mask(mask: Image.Image, dx: float, dy: float, width: int = 3) -> Image.Image:
    """Light only on the side facing (dx, dy): shifted, dilated copy minus body."""
    glow = mask
    for _ in range(max(1, width // 2)):
        glow = glow.filter(ImageFilter.MaxFilter(3))
    glow = Image.fromarray(
        np.roll(np.asarray(glow, dtype=np.uint8), (int(round(dy)), int(round(dx))), axis=(0, 1))
    )
    out = Image.composite(glow, Image.new("L", mask.size, 0), mask.point(lambda v: 255 - v))
    return out.filter(ImageFilter.GaussianBlur(0.8))


def silhouette(img, mask, ink, rim=None, rim_dir=(-1, -1), rim_w=4):
    if rim is not None:
        rm = rim_mask(mask, rim_dir[0] * max(2, rim_w), rim_dir[1] * max(2, rim_w), rim_w)
        stamp(img, rm, rim)
    stamp(img, mask, ink)
    return img


def ink_and_fill(img, mask, fill, ink, ow=5):
    edge = mask
    for _ in range(max(1, ow // 2)):
        edge = edge.filter(ImageFilter.MaxFilter(3))
    stamp(img, edge, ink)
    stamp(img, mask, fill)
    return img


def outline_only(img, mask, ink, ow=5):
    edge = mask
    for _ in range(max(1, ow // 2)):
        edge = edge.filter(ImageFilter.MaxFilter(3))
    ring = Image.composite(edge, Image.new("L", mask.size, 0), mask.point(lambda v: 255 - v))
    stamp(img, ring, ink)
    return img


# ---------------------------------------------------------------------------
# The hand — displayed flat, back of the hand to us, fingers up.
# Unit space: palm 0.92 wide, total hand height ≈ 2.0. `size` = 1 unit.
# ---------------------------------------------------------------------------

PALM = [
    (-0.46, 0.62), (-0.50, 0.18), (-0.47, -0.30), (-0.34, -0.50),
    (-0.10, -0.56), (0.16, -0.55), (0.38, -0.44), (0.46, -0.18),
    (0.44, 0.20), (0.36, 0.50), (0.16, 0.60), (-0.22, 0.62),
]

#            base x, base y, len1, len2, width, splay, curl_bias
FINGERS = [
    (-0.31, -0.44, 0.44, 0.34, 0.168, -0.15, 1.00),  # index
    (-0.095, -0.50, 0.50, 0.38, 0.180, -0.02, 1.00),  # middle
    (0.115, -0.47, 0.46, 0.35, 0.170, 0.10, 0.98),   # ring
    (0.305, -0.35, 0.34, 0.27, 0.150, 0.24, 0.88),   # pinky
]

THUMB_BASE = (0.36, 0.16)
THUMB_MID = (0.66, 0.02)
THUMB_LEN2 = 0.30
THUMB_W = 0.20


def hand_parts(size, curl=0.5, thumb=0.5, spread=1.0, splay_extra=0.0):
    """Return (polygon, is_stroke, width) tuples in local unit space."""
    parts = [(PALM, False, 0.0)]
    for bx, by, l1, l2, wd, splay, bias in FINGERS:
        a1 = splay * (1.0 + splay_extra)  # splay from vertical
        p0 = (bx * spread, by)
        p1 = (p0[0] + math.sin(a1) * l1, p0[1] - math.cos(a1) * l1)
        a2 = a1 + curl * 1.15 * bias
        p2 = (p1[0] + math.sin(a2) * l2, p1[1] - math.cos(a2) * l2)
        parts.append(([p0, p1, p2], True, wd))
    a = 0.30 + thumb * 0.85
    t2 = (THUMB_MID[0] + math.cos(a) * THUMB_LEN2, THUMB_MID[1] - math.sin(a) * THUMB_LEN2)
    parts.append(([THUMB_BASE, THUMB_MID, t2], True, THUMB_W))
    return parts


def hand_mask(w, h, cx, cy, size, angle=0.0, curl=0.5, thumb=0.5, spread=1.0, wrist=True):
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    ca, sa = math.cos(angle), math.sin(angle)

    def T(p):
        x, y = p[0] * size, p[1] * size
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)

    for pts, stroke, wd in hand_parts(size, curl, thumb, spread):
        if not stroke:
            d.polygon([T(p) for p in pts], fill=255)
        else:
            q = [T(p) for p in pts]
            d.line(q, fill=255, width=max(1, int(round(wd * size))), joint="curve")
            r = wd * size / 2
            for p in q:
                d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=255)
    if wrist:
        d.polygon([T(p) for p in [(-0.38, 0.52), (0.34, 0.56), (0.52, 1.35), (-0.60, 1.35)]], fill=255)
    return m


def draw_hand(
    img, pal, cx, cy, size, angle=0.0, curl=0.5, thumb=0.5, spread=1.0,
    skin=None, shade=None, ink=None, sleeve=True, ow=5, wrist=True, backlight=False,
):
    w, h = img.size
    ink = ink or pal["ink"]
    skin = skin or pal["skin"]
    shade = shade or pal.get("skin-shade", ink)
    ca, sa = math.cos(angle), math.sin(angle)

    def T(p):
        x, y = p[0] * size, p[1] * size
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)

    if sleeve:
        sm = Image.new("L", (w, h), 0)
        sd = ImageDraw.Draw(sm)
        sd.polygon([T(p) for p in [(-0.44, 0.60), (0.40, 0.62), (0.70, 2.3), (-0.80, 2.3)]], fill=255)
        ink_and_fill(img, sm, pal.get("pine", ink), ink, ow)
        # cuff band
        cm = Image.new("L", (w, h), 0)
        cd = ImageDraw.Draw(cm)
        cd.polygon([T(p) for p in [(-0.42, 0.58), (0.38, 0.60), (0.44, 0.82), (-0.48, 0.80)]], fill=255)
        ink_and_fill(img, cm, pal.get("rust", ink), ink, max(3, ow - 2))

    m = hand_mask(w, h, cx, cy, size, angle, curl, thumb, spread, wrist)

    if backlight:
        silhouette(img, m, ink, rim=skin, rim_dir=(0, -1), rim_w=6)
        # interior glow suggests the lit lantern
        glow = m.filter(ImageFilter.GaussianBlur(size * 0.12))
        stamp(img, glow, shade)
        stamp(img, m.point(lambda v: int(v * 0.85)), skin)
        outline_only(img, m, ink, ow)
        return img

    # flat fill + a soft shade on the lower-right, clipped by the hand
    stamp(img, m, skin)
    grad = Image.new("L", (w, h), 0)
    gd = ImageDraw.Draw(grad)
    for i in range(0, w, 3):
        v = int(150 * max(0.0, (i / w - 0.40)) / 0.60)
        gd.line([(i, 0), (i, h)], fill=v)
    grad = grad.filter(ImageFilter.GaussianBlur(26))
    shade_clip = Image.composite(grad, Image.new("L", (w, h), 0), m)
    img.paste(Image.new("RGB", (w, h), shade), (0, 0), shade_clip.point(lambda v: int(v * 0.55)))
    outline_only(img, m, ink, ow)

    # creases
    d = ImageDraw.Draw(img)
    for pts, stroke, wd in hand_parts(size, curl, thumb, spread):
        if not stroke or wd > 0.19:
            continue
        p0, p1, p2 = pts
        a, b = T(p1)
        c, e = T(p0)
        nx, ny = -(b - e), (a - c)
        L = math.hypot(nx, ny) or 1
        nx, ny = nx / L * wd * size * 0.42, ny / L * wd * size * 0.42
        d.line([(a - nx, b - ny), (a + nx, b + ny)], fill=shade, width=3)
        f = T(p2)
        d.ellipse([f[0] - 4, f[1] - 4, f[0] + 4, f[1] + 4], fill=shade)
    # knuckle dimples + palm crease
    for bx, by, *_ in FINGERS:
        x, y = T((bx * 0.96, by + 0.06))
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=shade)
    d.line([T((-0.30, 0.16)), T((-0.04, 0.32)), T((0.28, 0.22))], fill=shade, width=4, joint="curve")
    return img


# ---------------------------------------------------------------------------
# Silhouette figures, normalized: cy = ground, height = 1.0 * size
# ---------------------------------------------------------------------------

HEAD_P = [
    # profile, facing right. Radius ~0.5, scaled by hs.
    (-0.44, -0.02), (-0.42, -0.26), (-0.22, -0.42), (0.06, -0.43),
    (0.28, -0.33), (0.38, -0.15), (0.39, -0.02),
    (0.44, 0.06), (0.58, 0.16), (0.43, 0.20),   # nose
    (0.45, 0.28), (0.40, 0.34), (0.36, 0.44),   # mouth / chin
    (0.20, 0.50), (0.03, 0.50),
    (0.02, 0.60), (-0.02, 0.70),                # neck
    (-0.16, 0.70),
    (-0.12, 0.44), (-0.34, 0.24), (-0.42, 0.04),
]

CAP_P = [
    (-0.50, -0.04), (-0.49, -0.28), (-0.30, -0.48), (0.02, -0.53),
    (0.30, -0.44), (0.42, -0.22), (0.42, -0.06),
    (0.20, 0.00), (-0.30, -0.01),
]

BEARD_P = [
    (-0.30, 0.10), (-0.04, 0.16), (0.16, 0.26), (0.28, 0.44),
    (0.12, 0.54), (-0.06, 0.52), (-0.20, 0.40),
]


def _xf(T, pts):
    return [T(p) for p in pts]


def keeper_mask(w, h, cx, cy, size, *, walk=0.0, lean=0.0, facing=1, lantern=True, hand_up=0.0):
    """A stooped keeper in a long coat: a simple, deliberate pictogram.

    Height = size (crown to sole). Feet at cy.
    Landmarks: crown -1.0, chin -0.80, shoulder -0.775, coat hem -0.33,
    wrist -0.52.
    """
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    ca, sa = math.cos(lean), math.sin(lean)

    def T(p):
        x, y = p[0] * size * facing, p[1] * size
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)

    sw = math.sin(walk)

    # --- legs (thin, slight stride)
    for side in (-1, 1):
        ox = side * 0.045 + sw * side * 0.028
        d.polygon(_xf(T, [(ox - 0.030, -0.02), (ox + 0.030, -0.02),
                          (ox + 0.026, -0.36), (ox - 0.026, -0.36)]), fill=255)
        # boot
        d.polygon(_xf(T, [(ox - 0.034, 0.0), (ox + 0.034 + side * 0.018, 0.0),
                          (ox + 0.034 + side * 0.018, -0.055), (ox - 0.034, -0.055)]), fill=255)

    # --- coat: a narrow A-line from shoulder to hem
    d.polygon(_xf(T, [
        (-0.105, -0.780), (0.115, -0.785), (0.140, -0.640),
        (0.170, -0.330), (0.120, -0.318), (-0.140, -0.326),
        (-0.168, -0.462), (-0.138, -0.640),
    ]), fill=255)
    # a single hem notch in the middle
    d.polygon(_xf(T, [(-0.020, -0.318), (0.030, -0.322), (0.020, -0.375)]), fill=0)

    # --- arm out to the lantern, angled down
    hx, hy = 0.185, -0.520 - hand_up
    arm = _xf(T, [(0.045, -0.760), (0.115, -0.640), (hx, hy)])
    d.line(arm, fill=255, width=max(3, int(0.052 * size)), joint="curve")
    for p in arm:
        r = 0.026 * size
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=255)
    fx_, fy_ = T((hx, hy))
    fr = 0.028 * size
    d.ellipse([fx_ - fr, fy_ - fr, fx_ + fr, fy_ + fr], fill=255)

    # --- neck + head
    d.polygon(_xf(T, [(0.010, -0.815), (0.075, -0.815), (0.068, -0.760), (0.008, -0.760)]), fill=255)
    hcx, hcy = 0.030, -0.900
    hr = 0.070 * size
    cxp, cyp = T((hcx, hcy))
    d.ellipse([cxp - hr, cyp - hr, cxp + hr, cyp + hr], fill=255)
    # nose
    nx_, ny_ = T((hcx + 0.068, hcy + 0.005))
    d.polygon([T((hcx + 0.045, hcy - 0.020)), nx_, T((hcx + 0.040, hcy + 0.032))], fill=255)

    # --- cap with a brim
    d.polygon(_xf(T, [
        (hcx - 0.078, hcy - 0.010), (hcx - 0.072, hcy - 0.062),
        (hcx - 0.020, hcy - 0.090), (hcx + 0.040, hcy - 0.074),
        (hcx + 0.070, hcy - 0.036), (hcx + 0.086, hcy - 0.024),
        (hcx + 0.084, hcy - 0.004), (hcx - 0.078, hcy + 0.004),
    ]), fill=255)
    return m, T


def draw_keeper(
    img, pal, cx, cy, size, *, walk=0.0, lean=0.0, facing=1, ink=None, rim=None,
    lantern=True, hand_up=0.0, glow=0.85, silhouette_only=True, coat=None,
    rim_dir=(-1, -1), scarf=True,
):
    w, h = img.size
    ink = ink or pal["ink"]
    m, T = keeper_mask(w, h, cx, cy, size, walk=walk, lean=lean, facing=facing,
                       lantern=lantern, hand_up=hand_up)

    if rim is not None and size > 40:
        silhouette(img, m, ink, rim=rim, rim_dir=rim_dir, rim_w=max(2, int(size * 0.014)))
    else:
        stamp(img, m, ink)

    # scarf: a ribbon in colour, streaming back, drawn over the coat
    if scarf:
        d = ImageDraw.Draw(img)
        pts = []
        for i in range(6):
            u = i / 5
            pts.append(T((-0.02 - u * 0.20, -0.775 + 0.05 * u * u + 0.012 * math.sin(u * 4 + walk))))
        d.line(pts, fill=pal.get("avocado", ink), width=max(3, int(size * 0.030)), joint="curve")

    if lantern:
        lx, ly = T((0.185 * facing, -0.520 - hand_up))
        d = ImageDraw.Draw(img)
        ls = size * 0.058
        ly_l = ly + ls * 1.05
        if glow > 0:
            r = ls * (1.6 + 1.8 * glow)
            d.ellipse([lx - r, ly_l - r, lx + r, ly_l + r], fill=pal["gold"])
            r = ls * (1.1 + 0.9 * glow)
            d.ellipse([lx - r, ly_l - r, lx + r, ly_l + r], fill=pal["butter"])
        draw_lantern(img, pal, lx, ly_l, ls, glow=0.0, ink=ink)
    return img


def boy_mask(w, h, cx, cy, size):
    """The boy from behind; cy = his shoulder line, size = shoulder width."""
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    d.polygon([
        (cx - 1.10 * size, cy + 1.9 * size), (cx - 1.06 * size, cy + 0.52 * size),
        (cx - 0.74 * size, cy + 0.20 * size), (cx - 0.26 * size, cy + 0.02 * size),
        (cx + 0.26 * size, cy + 0.02 * size), (cx + 0.74 * size, cy + 0.20 * size),
        (cx + 1.06 * size, cy + 0.52 * size), (cx + 1.10 * size, cy + 1.9 * size),
    ], fill=255)
    r = 0.52 * size
    d.ellipse([cx - r, cy - 0.36 * size - r, cx + r, cy - 0.36 * size + r], fill=255)
    d.polygon([
        (cx - 0.58 * size, cy - 0.28 * size), (cx - 0.52 * size, cy - 0.66 * size),
        (cx - 0.20 * size, cy - 0.88 * size), (cx + 0.20 * size, cy - 0.88 * size),
        (cx + 0.52 * size, cy - 0.66 * size), (cx + 0.58 * size, cy - 0.28 * size),
    ], fill=255)
    return m


def draw_boy(img, pal, cx, cy, size, *, ink=None, cap=None, coat=None, rim=None, rim_dir=(-1, -1), silhouette=False):
    w, h = img.size
    ink = ink or pal["ink"]
    m = boy_mask(w, h, cx, cy, size)
    if silhouette:
        silhouette(img, m, ink, rim=rim, rim_dir=rim_dir, rim_w=4)
        return img
    ink_and_fill(img, m, coat or pal["brick"], ink, 6)
    d = ImageDraw.Draw(img)
    d.polygon([(cx - 0.60 * size, cy - 0.42 * size), (cx + 0.60 * size, cy - 0.42 * size),
               (cx + 0.60 * size, cy - 0.22 * size), (cx - 0.60 * size, cy - 0.22 * size)],
              fill=pal["rose"], outline=ink, width=3)
    d.ellipse([cx - 0.14 * size, cy - 1.02 * size, cx + 0.14 * size, cy - 0.74 * size], fill=pal["rose"], outline=ink, width=3)
    d.polygon([(cx - 0.64 * size, cy + 0.04 * size), (cx + 0.64 * size, cy + 0.04 * size),
               (cx + 0.60 * size, cy + 0.34 * size), (cx - 0.60 * size, cy + 0.34 * size)],
              fill=pal["avocado"], outline=ink, width=4)
    d.polygon([(cx + 0.44 * size, cy + 0.16 * size), (cx + 1.06 * size, cy + 0.50 * size),
               (cx + 0.92 * size, cy + 0.74 * size), (cx + 0.38 * size, cy + 0.40 * size)],
              fill=pal["avocado"], outline=ink, width=4)
    return img


def draw_lantern(img, pal, x, y, s, glow=1.0, ink=None):
    """s ≈ full lantern width."""
    ink = ink or pal["ink"]
    d = ImageDraw.Draw(img)
    if glow > 0.02:
        r = s * 1.7 * glow
        d.ellipse([x - r, y - r, x + r, y + r], fill=pal["gold"])
        r = s * 1.1 * glow
        d.ellipse([x - r, y - r, x + r, y + r], fill=pal["butter"])
    hw, hh = s * 0.34, s * 0.44
    d.polygon(
        [(x - hw * 0.68, y - hh), (x + hw * 0.68, y - hh), (x + hw, y), (x + hw * 0.68, y + hh),
         (x - hw * 0.68, y + hh), (x - hw, y)],
        fill=pal["butter"], outline=ink, width=max(2, int(s * 0.05)),
    )
    d.polygon([(x, y - hh * 0.44), (x + hw * 0.24, y + hh * 0.22), (x, y + hh * 0.54), (x - hw * 0.24, y + hh * 0.22)], fill=pal["cream"])
    d.rectangle([x - hw * 0.78, y - hh - s * 0.18, x + hw * 0.78, y - hh], fill=pal["rust"], outline=ink, width=max(2, int(s * 0.04)))
    d.rectangle([x - hw * 0.84, y + hh, x + hw * 0.84, y + hh + s * 0.16], fill=pal["brick"], outline=ink, width=max(2, int(s * 0.04)))
    d.arc([x - hw * 0.62, y - hh - s * 0.56, x + hw * 0.62, y - hh - s * 0.10], 180, 360, fill=ink, width=max(2, int(s * 0.05)))
    d.line([(x - hw, y - hh * 0.92), (x - hw, y + hh * 0.92)], fill=ink, width=max(2, int(s * 0.06)))
    d.line([(x + hw, y - hh * 0.92), (x + hw, y + hh * 0.92)], fill=ink, width=max(2, int(s * 0.06)))
    return img


def draw_gull(img, pal, x, y, size, flap=0.5, ink=None, tilt=0.0):
    ink = ink or pal["ink"]
    d = ImageDraw.Draw(img)
    up = 0.42 - flap * 0.9
    ca, sa = math.cos(tilt), math.sin(tilt)

    def P(px, py):
        return (x + (px * ca - py * sa) * size, y + (px * sa + py * ca) * size)

    d.line([P(-1, up * 0.6), P(-0.42, up * 0.14), P(0, 0.05), P(0.42, up * 0.14), P(1, up * 0.6)],
           fill=ink, width=max(2, int(size * 0.14)), joint="curve")
    return img
