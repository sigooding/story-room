"""NUMBER FOUR WITH A BULLET — rostrum camera, shot compositing, cards."""

from __future__ import annotations

import functools
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import cornatmos as at
import cornstyle as cs
from cornstyle import W, H, ease, ease_in, ease_out, ramp, clamp01, lerp
from shots_sh import SHOTS, PLATES, LAMPS, MOON, TITLE_DUR, END_DUR, timeline, total_duration

HERE = os.path.dirname(os.path.abspath(__file__))


def set_size(w: int, h: int) -> None:
    cs.set_size(w, h)
    plate.cache_clear()
    _caption_layer.cache_clear()
    _ring_card.cache_clear()


# ---------------------------------------------------------------------------
# Plates
# ---------------------------------------------------------------------------


@functools.lru_cache(maxsize=16)
def plate(name: str) -> Image.Image:
    """Load a plate, held at a working size with headroom for the camera."""
    img = Image.open(os.path.join(HERE, PLATES[name])).convert("RGB")
    # Keep ~1.6x the output width so the tightest push still resolves.
    target_w = int(cs.W * 1.6)
    if img.width < target_w:
        img = img.resize((target_w, round(img.height * target_w / img.width)), Image.LANCZOS)
    elif img.width > target_w * 1.9:
        img = img.resize((target_w * 2, round(img.height * target_w * 2 / img.width)),
                         Image.LANCZOS)
    return img


def camera_frame(src: str, cam, u: float) -> Image.Image:
    """Crop the plate for progress u in 0..1 and resize to the canvas."""
    p = plate(src)
    pw, ph = p.size
    kind = cam[0]

    if kind == "push":
        _, z0, z1, ax, ay = cam
        z = lerp(z0, z1, ease(u))
    elif kind == "pull":
        _, z0, z1, ax, ay = cam
        z = lerp(z0, z1, ease(u))
    elif kind == "pan":
        _, z, ax0, ay0, ax1, ay1 = cam
        e = ease(u)
        ax, ay = lerp(ax0, ax1, e), lerp(ay0, ay1, e)
    elif kind == "static":
        _, z, ax, ay = cam
    elif kind == "drift":
        _, z, ax, ay, amp = cam
        ax += amp * (math.sin(u * 7.1) * 0.7 + math.sin(u * 2.9 + 1.3) * 0.5)
        ay += amp * (math.sin(u * 5.3 + 0.6) * 0.6 + math.sin(u * 3.7) * 0.4)
    else:
        raise ValueError(f"unknown camera {kind!r}")

    # breathe: the sheet is never perfectly still on the rostrum
    z *= 1.0 + 0.0016 * math.sin(u * math.pi * 2 * 1.3)

    cover = max(cs.W / pw, cs.H / ph)
    s = cover * z
    win_w, win_h = cs.W / s, cs.H / s
    cx, cy = ax * pw, ay * ph
    x0 = min(max(cx - win_w / 2, 0.0), max(0.0, pw - win_w))
    y0 = min(max(cy - win_h / 2, 0.0), max(0.0, ph - win_h))
    box = (x0, y0, x0 + min(win_w, pw), y0 + min(win_h, ph))
    return p.resize((cs.W, cs.H), Image.LANCZOS, box=box)


def _frac_in_view(src: str, cam, u: float, fx: float, fy: float):
    """Map a plate-space fraction into the current frame's fractions."""
    p = plate(src)
    pw, ph = p.size
    kind = cam[0]
    if kind in ("push", "pull"):
        _, z0, z1, ax, ay = cam
        z = lerp(z0, z1, ease(u))
    elif kind == "pan":
        _, z, ax0, ay0, ax1, ay1 = cam
        e = ease(u)
        ax, ay = lerp(ax0, ax1, e), lerp(ay0, ay1, e)
    elif kind == "static":
        _, z, ax, ay = cam
    else:
        _, z, ax, ay, amp = cam
        ax += amp * (math.sin(u * 7.1) * 0.7 + math.sin(u * 2.9 + 1.3) * 0.5)
        ay += amp * (math.sin(u * 5.3 + 0.6) * 0.6 + math.sin(u * 3.7) * 0.4)
    z *= 1.0 + 0.0016 * math.sin(u * math.pi * 2 * 1.3)

    cover = max(cs.W / pw, cs.H / ph)
    s = cover * z
    win_w, win_h = cs.W / s, cs.H / s
    cx, cy = ax * pw, ay * ph
    x0 = min(max(cx - win_w / 2, 0.0), max(0.0, pw - win_w))
    y0 = min(max(cy - win_h / 2, 0.0), max(0.0, ph - win_h))
    return (fx * pw - x0) / win_w, (fy * ph - y0) / win_h, 1.0 / max(1e-6, win_w / pw)


# ---------------------------------------------------------------------------
# Captions — 1965 trailer lettering, set on a soft slab
# ---------------------------------------------------------------------------


@functools.lru_cache(maxsize=48)
def _caption_layer(text: str, chart: bool):
    """Pre-render a caption to (rgb, alpha) arrays. Cached: text never moves."""
    size = int(cs.H * (0.0305 if chart else 0.0345))
    name = "bowlby-one" if chart else "special-elite"
    f = cs.font(name, size)

    scratch = Image.new("RGB", (cs.W, cs.H))
    d0 = ImageDraw.Draw(scratch)
    tracking = size * (0.085 if chart else 0.012)
    lines = cs.wrap(d0, text, f, cs.W * (0.80 if chart else 0.74))

    lh = int(size * 1.62)
    block_h = lh * len(lines)
    y_base = int(cs.H * 0.845) - block_h // 2

    pad_x, pad_y = int(cs.W * 0.035), int(size * 0.80)
    widths = []
    for ln in lines:
        widths.append(sum(cs.text_w(d0, ch, f) for ch in ln) + tracking * max(0, len(ln) - 1))
    slab_w = int(max(widths) + pad_x * 2)
    slab_h = int(block_h + pad_y * 1.7)
    sx0 = (cs.W - slab_w) // 2
    sy0 = y_base - pad_y

    # the slab: a soft printed block, not a box
    slab = Image.new("L", (cs.W, cs.H), 0)
    sd = ImageDraw.Draw(slab)
    sd.rounded_rectangle([sx0, sy0, sx0 + slab_w, sy0 + slab_h],
                         radius=int(size * 0.35), fill=168)
    slab = slab.filter(ImageFilter.GaussianBlur(size * 0.42))

    # the type
    ink = Image.new("L", (cs.W, cs.H), 0)
    idr = ImageDraw.Draw(ink)
    for i, ln in enumerate(lines):
        cs.tracked(idr, (cs.W / 2, y_base + lh * i + lh * 0.5), ln, f, 255, tracking)

    # a misregistered magenta ghost under the type, the way a cheap trailer did it
    ghost = ink.filter(ImageFilter.GaussianBlur(0.6))
    ga = np.asarray(ghost, dtype=np.float32) / 255.0
    ga = np.roll(ga, (1, -2), axis=(0, 1))

    ia = np.asarray(ink, dtype=np.float32) / 255.0
    sa = np.asarray(slab, dtype=np.float32) / 255.0

    body = np.array(cs.PINK if chart else cs.CREAM, dtype=np.float32)
    rgb = np.zeros((cs.H, cs.W, 3), dtype=np.float32)
    rgb += np.array(cs.NIGHT, dtype=np.float32)[None, None, :] * (sa * 0.92)[..., None]
    rgb += np.array(cs.TEAL, dtype=np.float32)[None, None, :] * (ga * 0.55)[..., None]
    rgb += body[None, None, :] * ia[..., None]

    alpha = np.clip(sa * 0.80 + ga * 0.55 + ia, 0, 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        rgb = np.where(alpha[..., None] > 0.004, rgb / np.maximum(alpha[..., None], 1e-4), 0.0)
    return np.clip(rgb, 0, 255).astype(np.float32), alpha.astype(np.float32)


def draw_caption(frame: Image.Image, text: str, local: float, dur: float,
                 chart: bool = False) -> Image.Image:
    a = min(ramp(local, 0.30, 1.10), 1.0 - ramp(local, dur - 0.85, dur - 0.18))
    if a <= 0.004:
        return frame
    rgb, alpha = _caption_layer(text, chart)
    arr = np.asarray(frame, dtype=np.float32)
    m = (alpha * a)[..., None]
    return Image.fromarray(np.clip(arr * (1 - m) + rgb * m, 0, 255).astype(np.uint8), "RGB")


# ---------------------------------------------------------------------------
# One shot
# ---------------------------------------------------------------------------


def render_shot(shot: dict, u: float, t_local: float, frame_no: int) -> Image.Image:
    src, cam, fx = shot["src"], shot["camera"], shot.get("fx", {})
    img = camera_frame(src, cam, u)
    t = t_local

    if "daylight" in fx:
        (x, y, r), s = fx["daylight"]
        vx, vy, zs = _frac_in_view(src, cam, u, x, y)
        img = at.glow(img, vx, vy, r * zs, cs.AMBER, s, softness=1.5)

    if "moon" in fx and src in MOON:
        mx, my, mr = MOON[src]
        vx, vy, zs = _frac_in_view(src, cam, u, mx, my)
        img = at.glow(img, vx, vy, mr * zs, cs.MOON, 0.30 * fx["moon"], softness=2.2)

    if "lamps" in fx and src in LAMPS:
        lamps = []
        for (lx, ly, lr) in LAMPS[src]:
            vx, vy, zs = _frac_in_view(src, cam, u, lx, ly)
            lamps.append((vx, vy, lr * zs))
        img = at.headlamps(img, t, lamps, strength=fx["lamps"])

    if "beam" in fx:
        (bx, by), ang, spread, length, s = fx["beam"]
        vx, vy, zs = _frac_in_view(src, cam, u, bx, by)
        img = at.beam(img, (vx, vy), ang, spread, length * zs, s, t=t, jitter=0.35)

    if "dial" in fx:
        (dx, dy, dw, dh), s = fx["dial"]
        vx, vy, zs = _frac_in_view(src, cam, u, dx, dy)
        img = at.dial(img, vx, vy, dw * zs, dh * zs, t, s)

    if "juke" in fx:
        (jx, jy, jr), s = fx["juke"]
        vx, vy, zs = _frac_in_view(src, cam, u, jx, jy)
        breathe = 1.0 + 0.06 * math.sin(t * 1.3)
        img = at.glow(img, vx, vy, jr * zs, cs.AMBER, s * breathe, softness=1.6)
        img = at.glow(img, vx, vy, jr * zs * 0.45, cs.ROSE, s * 0.45 * breathe, softness=2.0)

    if "tv" in fx:
        region, s = fx["tv"]
        x0, y0, x1, y1 = region
        vx0, vy0, _ = _frac_in_view(src, cam, u, x0, y0)
        vx1, vy1, _ = _frac_in_view(src, cam, u, x1, y1)
        img = at.television(img, t, (vx0, vy0, vx1, vy1), s)

    if "corn" in fx:
        region, amt = fx["corn"]
        x0, y0, x1, y1 = region
        vx0, vy0, _ = _frac_in_view(src, cam, u, x0, y0)
        vx1, vy1, _ = _frac_in_view(src, cam, u, x1, y1)
        img = at.corn_breath(img, t, (vx0, vy0, vx1, vy1), amt)

    if "rings" in fx:
        r = dict(fx["rings"])
        vx, vy, zs = _frac_in_view(src, cam, u, r.pop("cx"), r.pop("cy"))
        r["rmax"] = r.get("rmax", 1.5) * max(0.4, zs)
        img = at.rings(img, t, vx, vy, **r)

    if "motes" in fx:
        region, n = fx["motes"]
        x0, y0, x1, y1 = region
        vx0, vy0, _ = _frac_in_view(src, cam, u, x0, y0)
        vx1, vy1, _ = _frac_in_view(src, cam, u, x1, y1)
        img = at.motes(img, t, (vx0, vy0, vx1, vy1), n=n, seed=hash(shot["id"]) % 9973)

    if fx.get("bloom"):
        img = at.bloom(img, threshold=0.78, strength=fx["bloom"], blur=cs.W * 0.012)

    if shot.get("caption"):
        chart = shot["caption"].isupper() or shot["caption"].startswith("No. 4")
        img = draw_caption(img, shot["caption"], t, shot["dur"], chart)

    return img


# ---------------------------------------------------------------------------
# Title and end cards
# ---------------------------------------------------------------------------


@functools.lru_cache(maxsize=2)
def _ring_card() -> np.ndarray:
    """The night field the cards are printed on: a graded blue with a horizon."""
    yy = np.linspace(0, 1, cs.H, dtype=np.float32)[:, None]
    top = np.array(cs.NIGHT, dtype=np.float32)
    mid = np.array(cs.NAVY, dtype=np.float32)
    low = np.array(cs.PETROL, dtype=np.float32)
    g = np.where(yy < 0.62,
                 top + (mid - top) * (yy / 0.62),
                 mid + (low - mid) * ((yy - 0.62) / 0.38))
    img = np.repeat(g[:, None, :], cs.W, axis=1).reshape(cs.H, cs.W, 3)
    return img.astype(np.float32)


def _card_base(t: float) -> Image.Image:
    arr = _ring_card().copy()
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    # the motif: four rings, always running, low on the card
    img = at.rings(img, t, 0.5, 0.80, period=3.2, count=4, strength=0.17,
                   colour=cs.CREAM, rmax=1.5, thickness=0.030, squash=0.34)
    return img


def title_card(u: float, t: float) -> Image.Image:
    img = _card_base(t)
    d = ImageDraw.Draw(img)
    T = u * TITLE_DUR

    big = cs.font("bowlby-one", int(cs.H * 0.118))
    small = cs.font("special-elite", int(cs.H * 0.0285))
    tiny = cs.font("special-elite", int(cs.H * 0.0235))

    def slam(text, y, when, colour, f, tracking, ghost=cs.TEAL):
        a = ramp(T, when, when + 0.45)
        if a <= 0.01:
            return
        # a 1965 optical: the word arrives slightly large and settles
        over = (1 - ease_out(clamp01((T - when) / 0.55))) * 0.045
        lay = Image.new("L", (cs.W, cs.H), 0)
        ld = ImageDraw.Draw(lay)
        cs.tracked(ld, (cs.W / 2, y), text, f, 255, tracking)
        if over > 0.001:
            s = 1 + over
            lay = lay.resize((int(cs.W * s), int(cs.H * s)), Image.BILINEAR).crop(
                (int(cs.W * (s - 1) / 2), int(cs.H * (s - 1) / 2),
                 int(cs.W * (s - 1) / 2) + cs.W, int(cs.H * (s - 1) / 2) + cs.H))
        la = np.asarray(lay, dtype=np.float32) / 255.0 * a
        base = np.asarray(img, dtype=np.float32)
        gh = np.roll(la, (3, -5), axis=(0, 1)) * 0.65
        base = base * (1 - gh[..., None]) + np.array(ghost, dtype=np.float32) * gh[..., None]
        base = base * (1 - la[..., None]) + np.array(colour, dtype=np.float32) * la[..., None]
        img.paste(Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB"))

    slam("NUMBER FOUR", cs.H * 0.335, 0.9, cs.CREAM, big, cs.H * 0.012)
    slam("WITH A BULLET", cs.H * 0.470, 2.0, cs.PINK, big, cs.H * 0.010)

    # the bullet itself: the Billboard dot, punched in late
    ab = ramp(T, 3.1, 3.5)
    if ab > 0.01:
        r = int(cs.H * 0.030 * (1 + (1 - ease_out(clamp01((T - 3.1) / 0.5))) * 0.9))
        cx, cy = int(cs.W * 0.50), int(cs.H * 0.566)
        lay = Image.new("L", (cs.W, cs.H), 0)
        ImageDraw.Draw(lay).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
        la = np.asarray(lay, dtype=np.float32) / 255.0 * ab
        base = np.asarray(img, dtype=np.float32)
        base = base * (1 - la[..., None]) + np.array(cs.GOLD, dtype=np.float32) * la[..., None]
        img.paste(Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB"))

    a2 = ramp(T, 4.6, 5.4) * (1 - ramp(T, TITLE_DUR - 1.5, TITLE_DUR - 0.5))
    if a2 > 0.01:
        d2 = ImageDraw.Draw(img)
        col = tuple(int(c * a2 + cs.NAVY[i] * (1 - a2)) for i, c in enumerate(cs.BONE))
        cs.tracked(d2, (cs.W / 2, cs.H * 0.655),
                   "a short film in twelve drawings", small, col, cs.H * 0.004)
    a3 = ramp(T, 6.3, 7.1) * (1 - ramp(T, TITLE_DUR - 1.5, TITLE_DUR - 0.5))
    if a3 > 0.01:
        d3 = ImageDraw.Draw(img)
        col = tuple(int(c * a3 + cs.NAVY[i] * (1 - a3)) for i, c in enumerate(cs.GOLD))
        cs.tracked(d3, (cs.W / 2, cs.H * 0.722),
                   "SHILOH COUNTY  ·  IOWA  ·  1965", tiny, col, cs.H * 0.009)

    # fade the whole card out into the first shot
    f = 1 - ramp(T, TITLE_DUR - 1.0, TITLE_DUR)
    if f < 0.999:
        arr = np.asarray(img, dtype=np.float32) * f
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    return img


def end_card(u: float, t: float) -> Image.Image:
    img = _card_base(t)
    T = u * END_DUR
    d = ImageDraw.Draw(img)

    head = cs.font("special-elite", int(cs.H * 0.044))
    small = cs.font("special-elite", int(cs.H * 0.0235))

    a1 = ramp(T, 0.6, 1.6) * (1 - ramp(T, END_DUR - 1.4, END_DUR - 0.4))
    if a1 > 0.01:
        col = tuple(int(c * a1 + cs.NAVY[i] * (1 - a1)) for i, c in enumerate(cs.CREAM))
        cs.tracked(d, (cs.W / 2, cs.H * 0.360),
                   "for everyone who ever gave the note", head, col, cs.H * 0.004)

    a2 = ramp(T, 2.8, 3.8) * (1 - ramp(T, END_DUR - 1.4, END_DUR - 0.4))
    if a2 > 0.01:
        col = tuple(int(c * a2 + cs.NAVY[i] * (1 - a2)) for i, c in enumerate(cs.GOLD))
        cs.tracked(d, (cs.W / 2, cs.H * 0.470),
                   "THE SHILOH FOUR NEVER TRAVELLED", small, col, cs.H * 0.010)

    a3 = ramp(T, 5.2, 6.2) * (1 - ramp(T, END_DUR - 1.4, END_DUR - 0.4))
    if a3 > 0.01:
        col = tuple(int(c * a3 + cs.NAVY[i] * (1 - a3)) for i, c in enumerate(cs.BONE))
        lines = [
            "Shiloh County, the Shiloh Four and their record are invented.",
            "The plates are generated illustrations in a locked 1965 style;",
            "the score, the corn and the grain are synthesised.",
            "This is not an archival print.",
        ]
        for i, ln in enumerate(lines):
            cs.tracked(d, (cs.W / 2, cs.H * (0.625 + i * 0.047)), ln, small, col, cs.H * 0.002)

    f = ramp(T, 0.0, 0.8) * (1 - ramp(T, END_DUR - 1.2, END_DUR))
    arr = np.asarray(img, dtype=np.float32) * f
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


# ---------------------------------------------------------------------------
# One frame of the finished film
# ---------------------------------------------------------------------------

_TL = None
_DUR = None


def _tl():
    global _TL, _DUR
    if _TL is None:
        _TL, _DUR = timeline(), total_duration()
    return _TL


def render_frame(t: float, size=None) -> Image.Image:
    if size:
        set_size(*size)
    tl = _tl()
    n = int(round(t * cs.FPS))

    if t < TITLE_DUR:
        img = title_card(clamp01(t / TITLE_DUR), t)
        return at.litho_pass(img, n, dots=0.55, grain=1.0, misreg=(1.8, -1.3))

    end_t0 = _DUR - END_DUR
    if t >= end_t0:
        u = clamp01((t - end_t0) / END_DUR)
        img = end_card(u, t)
        return at.litho_pass(img, n, dots=0.55, grain=1.0, misreg=(1.8, -1.3))

    for (t0, t1, shot) in tl:
        if t0 <= t < t1:
            local = t - t0
            u = clamp01(local / shot["dur"])
            img = render_shot(shot, u, local, n)
            fi = shot.get("fade_in")
            if fi:
                img = Image.fromarray(
                    (np.asarray(img, dtype=np.float32) * ramp(local, 0, fi)).astype(np.uint8), "RGB")
            fo = shot.get("fade_out")
            if fo:
                k = 1 - ramp(local, shot["dur"] - fo, shot["dur"])
                img = Image.fromarray(
                    (np.asarray(img, dtype=np.float32) * k).astype(np.uint8), "RGB")
            # the plates already carry a printed screen; ours sits lightly on top
            return at.litho_pass(img, n, dots=0.34, grain=0.85)

    return at.litho_pass(Image.new("RGB", (cs.W, cs.H), cs.NIGHT), n)
