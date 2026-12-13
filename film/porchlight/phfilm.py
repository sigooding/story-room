"""PORCHLIGHT — the picture.

A rostrum camera over eleven illustrated plates; light, rain, searchlights,
static and dust are drawn per frame; the whole thing is printed and pushed a
stop on the way out.
"""

from __future__ import annotations

import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import atmos
from plstyle import (
    W, H, FPS, PAL, MUSTARD, OCHRE, CREAM, BONE, RUST, INK, TEAL, TEAL_MID, PAPER,
    ease, ease_in, ease_out, ease_in_out, ramp, clamp01, mattes,
    caption_arrays, text_layer, title_block, font, screen,
)
from shots_ph import PLATES, SHOTS, TITLE_DUR, END_DUR, DURATION, shot_at

HERE = os.path.dirname(os.path.abspath(__file__))
PLATE_CACHE: dict[str, Image.Image] = {}

SIZE = {"w": W, "h": H}


def set_size(w: int, h: int):
    """Re-target the delivery size (the cards and mattes rebuild at that size)."""
    global W, H
    if w == W and h == H:
        return
    import plstyle
    import atmos as _a

    W, H = w, h
    plstyle.W, plstyle.H = w, h
    _a.W, _a.H = w, h
    plstyle._MATTES.clear()
    PLATE_CACHE.clear()
    SIZE["w"], SIZE["h"] = w, h


def plate(name: str) -> Image.Image:
    """The plate, upscaled so a 1.0 camera is a *cover* crop, not a zoom.

    The camera used to be handed a plate that had already been scaled 1.45x, so
    its "cover" calculation cropped to ~47% of the drawing and every shot in the
    film was silently pre-zoomed about 2x: heads, sills and doorjambs fell out
    of frame. The scale factor below is derived rather than guessed, so z=1.0
    now means cover-of-the-output and nothing more.
    """
    if name not in PLATE_CACHE:
        p = os.path.join(HERE, PLATES[name])
        im = Image.open(p).convert("RGB")
        # upscale only enough that a modest push still samples real pixels
        k = max((W / im.width) * 1.06, (H / im.height) * 1.06, 1.0)
        if k > 1.0:
            im = im.resize((int(round(im.width * k)), int(round(im.height * k))),
                           Image.LANCZOS)
        PLATE_CACHE[name] = im
    return PLATE_CACHE[name]


# ---------------------------------------------------------------------------
# Camera
# ---------------------------------------------------------------------------

def camera_frame(src: str, cam, u: float, t: float) -> Image.Image:
    img = plate(src)
    pw, ph = img.size
    kind = cam[0]
    ax, ay = 0.5, 0.5
    if kind == "static":
        z = cam[1]
        ax, ay = (cam[2], cam[3]) if len(cam) > 3 else (0.5, 0.5)
    elif kind in ("push", "pull"):
        _, z0, z1, ax, ay = cam
        z = z0 + (z1 - z0) * ease_in_out(u)
    elif kind == "pan":
        _, z, ax0, ay0, ax1, ay1 = cam
        e = ease_in_out(u)
        ax = ax0 + (ax1 - ax0) * e
        ay = ay0 + (ay1 - ay0) * e
    elif kind == "hand":
        _, z, ax, ay, amp = cam
        # a breathing drift, not a shake: two slow sines plus a small jitter
        ax += math.sin(t * 0.61 + 0.4) * amp + math.sin(t * 1.9) * amp * 0.3
        ay += math.cos(t * 0.47) * amp + math.cos(t * 2.3) * amp * 0.25
    else:
        z = 1.0

    # scale the plate up to *fill* the output, then crop. (This used to read
    # max(pw/W, ph/H), which is the reciprocal: it cropped the plate down to
    # roughly W*W/pw pixels and zoomed every shot in the film by ~1.5x on top of
    # the old plate pre-scaling — about 2x in total.)
    scale = max(W / pw, H / ph) * z
    cw, ch = W / scale, H / scale
    cw, ch = min(cw, pw), min(ch, ph)
    cx, cy = ax * pw, ay * ph
    x0 = min(max(0, cx - cw / 2), pw - cw)
    y0 = min(max(0, cy - ch / 2), ph - ch)
    out = img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))
    return out.filter(ImageFilter.GaussianBlur(0.35))


# ---------------------------------------------------------------------------
# Shot construction
# ---------------------------------------------------------------------------

_CAPTION_CACHE: dict[str, tuple] = {}


def _caption(text: str):
    """Captions are authored at 1x and scaled with the frame, so a 2x render
    gets 2x type rather than a small label in the corner."""
    key = (text, W, H)
    if key not in _CAPTION_CACHE:
        k = W / 918.0
        _CAPTION_CACHE[key] = caption_arrays(
            text, size=max(12, int(round(27 * k))), max_w=0.70,
            y=0.845)
    return _CAPTION_CACHE[key]


def _caption_alpha(local: float, dur: float) -> float:
    a = ease(local / 0.5) if local < 0.5 else 1.0
    if local > dur - 0.6:
        a = min(a, 1.0 - ease((local - (dur - 0.6)) / 0.6))
    return max(0.0, a)


def draw_caption(frame: Image.Image, text: str, local: float, dur: float) -> Image.Image:
    if not text:
        return frame
    a = _caption_alpha(local, dur)
    if a <= 0.01:
        return frame
    rgb, al = _caption(text)
    base = np.asarray(frame, dtype=np.float32)
    alpha = al * a
    out = base * (1 - alpha) + rgb * alpha
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def caption_layers():
    return _CAPTION_CACHE


def _lights_on(progress: float) -> float:
    """0..1 how many of the four porch lights have answered."""
    return clamp01(progress)


def render_shot(shot: dict, u: float, t_global: float, frame_no: int) -> Image.Image:
    fid = shot["id"]
    local = u * shot["dur"]
    dur = shot["dur"]
    fx = shot.get("fx", {})

    frame = camera_frame(shot["src"], shot["camera"], u, local)

    # --- always-on atmosphere: halation around the plate's own lamps
    if "bulb" in fx:
        bx, by, br = fx["bulb"][:3]
        wide = len(fx["bulb"]) > 3 and fx["bulb"][3] == "spill"
        if wide:
            frame = atmos.flicker_bulb(frame, bx, by, br, t_global, on=1.0,
                                       core=0.10, halo=0.42)
        else:
            frame = atmos.flicker_bulb(frame, bx, by, br, t_global, on=1.0)
    if "lamplight" in fx:
        lx, ly, lr, ls = fx["lamplight"]
        frame = atmos.glow(frame, lx, ly, lr, MUSTARD, ls, soft=2.0)
    if "daylight" in fx:
        dx, dy, dr, ds = fx["daylight"]
        frame = atmos.glow(frame, dx, dy, dr, CREAM, ds, soft=2.6)
    if "beam_cone" in fx:
        cx, cy, cr = fx["beam_cone"]
        # the listener's own cone, cold and hard
        frame = atmos.glow(frame, cx, cy + 0.18, cr * 1.5, BONE, 0.22, soft=1.5)
        frame = atmos.glow(frame, cx, cy, cr * 0.55, (255, 255, 245), 0.32, soft=1.3)

    if fx.get("porches_glow"):
        # a warm answer in each lit window; they brighten as the broadcast lands
        k = 1.0
        if "lights_on" in fx:
            k = _lights_on((local - fx["lights_on"][0]) / (fx["lights_on"][1] - fx["lights_on"][0]))
        for (x, y, r) in ((0.245, 0.705, 0.035), (0.675, 0.660, 0.028),
                          (0.845, 0.690, 0.030), (0.535, 0.575, 0.022),
                          (0.735, 0.545, 0.020)):
            frame = atmos.glow(frame, x, y, r, MUSTARD, 0.30 * k * (0.9 + 0.1 * math.sin(t_global * 1.7 + x * 9)))

    # --- searchlights
    if "sweep" in fx:
        y0, y1, period, strength, phase = fx["sweep"]
        # when the glare has somewhere to land (glass, a window), keep it there
        frame = atmos.sweep_across(frame, t_global, band=(y0, y1), period=period,
                                   strength=strength, phase=phase, thickness=0.9,
                                   mask=fx.get("glare"))
    if "beams" in fx:
        frame = atmos.searchlight_beams(frame, t_global, fx["beams"])

    # --- weather
    if "rain" in fx:
        region = fx.get("rain_region", (0.0, 0.0, 1.0, 1.0))
        frame = atmos.rain(frame, local, fx["rain"], region=region)
    if "puddle" in fx:
        x0, y0, x1, y1, amt = fx["puddle"]
        frame = atmos.rain_puddle_shimmer(frame, local, x0, y0, x1, y1, amt)

    # --- hardware
    if "beacon" in fx:
        bx, by = fx["beacon"]
        frame = atmos.beacon(frame, bx, by, t_global, strength=1.0)
        frame = atmos.glow(frame, bx, by, 0.16, RUST, 0.10, soft=2.2)
    if "rotors" in fx:
        frame = atmos.rotor_glints(frame, t_global, fx["rotors"])
    if "motes" in fx:
        frame = atmos.dust_motes(frame, local, fx["motes"], n=16, seed=abs(hash(fid)) % 900)

    # --- the carrier: static drops in when they find the signal
    if "static" in fx:
        a0, b0, amt = fx["static"]
        if a0 <= local <= b0:
            k = amt * (1.0 - abs((local - (a0 + b0) / 2) / ((b0 - a0) / 2)) ** 2)
            frame = atmos.tv_static(frame, t_global, clamp01(k))
    if "exposure" in fx:
        a0, b0 = fx["exposure"]
        if a0 <= local <= b0:
            frame = atmos.tv_static(frame, t_global, 0.25 * (1 - abs((local - (a0 + b0) / 2) / ((b0 - a0) / 2))))

    frame = atmos.vignette(frame, strength=0.85)

    # --- caption
    if shot.get("caption"):
        frame = draw_caption(frame, shot["caption"], local, dur)

    # --- exposure envelope
    a = 1.0
    fi = shot.get("fade_in", 0.0)
    if fi > 0:
        a *= ease(local / fi)
    # The splice: the outgoing frame dips a touch and the incoming one comes up
    # from the same dark key. Both ramps live inside a single frame's duration,
    # so they read as texture, not as a hole. `local` is exactly 0.0 on a cut, so
    # the head ramp has to start at 1.0 rather than at its own zero — otherwise
    # the first frame of the shot renders at 0.70x and every cut opens on black.
    if local <= 1e-6:
        a *= 1.0
    elif fi <= 0 and local < 0.042:
        a *= 0.70 + 0.30 * ease(local / 0.042)
    if a < 0.999:
        frame = Image.blend(Image.new("RGB", (W, H), (8, 8, 7)), frame, max(0.0, a))

    mis = fx.get("misreg", (1.5, -1.1))
    gr = fx.get("grain", 1.0)
    frame = atmos.print_pass(frame, frame_no, misreg=mis, grain=gr,
                             exposure=1.0, gate_hair=fx.get("hair", True))
    frame = atmos.scan_scars(frame, frame_no, amount=0.7 if fid in ("s17", "s19", "s23") else 0.35)
    return frame


# ---------------------------------------------------------------------------
# Cards
# ---------------------------------------------------------------------------

_CARD_CACHE: dict[tuple, Image.Image] = {}


def _bg_card(seed=1974):
    """A printed card ground: paper, a horizon, a low sun and a road."""
    m = mattes()
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    # sky bands
    d.rectangle([0, 0, W, H * 0.56], fill=(208, 178, 130))
    for i in range(9):
        y = H * (0.048 + i * 0.055)
        d.rectangle([0, y, W, y + H * 0.010], fill=(198, 166, 120))
        d.rectangle([0, y + H * 0.010, W, y + H * 0.012], fill=(216, 188, 142))
    # sun: a printed disc with rings
    cx, cy, r = W * 0.74, H * 0.40, H * 0.19
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=OCHRE)
    d.ellipse([cx - r * 0.82, cy - r * 0.82, cx + r * 0.82, cy + r * 0.82], fill=MUSTARD)
    for k, w in ((1.25, 5), (1.42, 3)):
        d.ellipse([cx - r * k, cy - r * k, cx + r * k, cy + r * k], outline=(198, 140, 66), width=w)
    # flat clouds
    for i in range(4):
        y = H * (0.14 + i * 0.09)
        x = (W * (0.03 + 0.19 * i) + rng.uniform(-30, 30))
        L = rng.uniform(W * 0.22, W * 0.38)
        d.rounded_rectangle([x, y, x + L, y + H * 0.017], radius=6, fill=(206, 166, 112))
    # land
    d.rectangle([0, H * 0.56, W, H], fill=INK)
    pts = [(-20, H)]
    for i in range(13):
        x = -20 + (W + 40) * i / 12
        y = H * (0.585 + 0.030 * math.sin(i * 1.9 + 0.6))
        pts.append((x, y))
    pts.append((W, H))
    d.polygon(pts, fill=INK)
    # a road going away to the left, and two poles
    road = [(W * 0.06, H), (W * 0.52, H), (W * 0.42, H * 0.585), (W * 0.245, H * 0.585)]
    d.polygon(road, fill=(44, 62, 60))
    for i in range(9):
        t = i / 8
        y = H * (0.99 - 0.40 * t)
        x = W * (0.29 - 0.03 * t)
        w = 26 * (1 - 0.75 * t)
        d.rectangle([x - w / 2, y - 8 * (1 - t), x + w / 2, y], fill=(214, 182, 128))
    for (px, sc) in ((0.16, 1.0), (0.11, 0.62)):
        x = W * px
        top = H * (0.585 - 0.42 * sc)
        d.line([(x, H * 0.585), (x, top)], fill=INK, width=int(6 * sc) + 2)
        d.line([(x - 26 * sc, top + 20 * sc), (x + 26 * sc, top + 20 * sc)], fill=INK, width=int(5 * sc) + 1)
        d.line([(x - 20 * sc, top + 46 * sc), (x + 20 * sc, top + 46 * sc)], fill=INK, width=int(4 * sc) + 1)
    # a single porch light, the whole film in one dot
    px, py = W * 0.205, H * 0.635
    d.rectangle([px - 7, py - 26, px + 7, py], fill=INK)
    d.rectangle([px - 15, py, px + 15, py + 4], fill=INK)
    img = atmos.glow(img, 0.205, 0.618, 0.050, MUSTARD, 0.95)
    img = atmos.glow(img, 0.205, 0.612, 0.016, (255, 246, 220), 1.0)
    # the small cousins, hanging in the sky
    for (lx, ly, ls) in ((0.55, 0.13, 1.0), (0.585, 0.215, 0.72)):
        d = ImageDraw.Draw(img)
        x, y = W * lx, H * ly
        d.ellipse([x - 13 * ls, y - 15 * ls, x + 13 * ls, y + 15 * ls], fill=(160, 104, 54), outline=INK, width=2)
        d.ellipse([x - 6 * ls, y - 7 * ls, x + 6 * ls, y + 7 * ls], fill=(30, 34, 32))
        for ang in (0.4, 2.1, 3.7, 5.2):
            ex, ey = x + math.cos(ang) * 34 * ls, y - 24 * ls + math.sin(ang) * 10 * ls
            d.line([(x, y - 12 * ls), (ex, ey)], fill=INK, width=max(1, int(2 * ls)))
        d.ellipse([x - 2, y - 27 * ls, x + 2, y - 23 * ls], fill=CREAM)
    return img


def title_card(u: float, t: float) -> Image.Image:
    """The main title, built beat by beat: ground, sun, title, credit."""
    key = ("title", W, H)
    if key not in _CARD_CACHE:
        _CARD_CACHE[key] = _bg_card()
    img = _CARD_CACHE[key].copy()

    # the sun is behind the title; let it bloom on the beat
    img = atmos.glow(img, 0.74, 0.40, 0.30 + 0.02 * math.sin(t * 0.9), MUSTARD, 0.22 + 0.05 * math.sin(t * 1.3))

    # a printed sky band that slides in to carry the title
    band_a = ease((u - 0.06) / 0.10) * (1 - ease((u - 0.94) / 0.14))
    if band_a > 0.01:
        band = Image.new("RGB", (W, H), (16, 22, 22))
        img = Image.blend(img, band, 0.55 * band_a)

    reveal = ramp(u, 0.10, 0.34)
    if reveal > 0.01:
        probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        size = int(H * 0.075)
        while size < int(H * 0.30):
            size += 2
            if probe.textlength("PORCHLIGHT", font=font("shrikhand", size)) > W * 0.84:
                size -= 2
                break
        layer = title_block("PORCHLIGHT", fontname="shrikhand", size=size,
                            colour=CREAM, shadow=RUST, pos=(W / 2, H * 0.365),
                            offset=(6, -5), tracking=0.0)
        # reveal by pulling the title down through a mask, like an optical printer
        arr = np.asarray(layer, dtype=np.float32).copy()
        cut = int(H * (0.26 + 0.42 * (1 - reveal)))
        arr[:cut, :, 3] = 0
        rgba = Image.fromarray(arr.astype(np.uint8), "RGBA")
        img = Image.alpha_composite(img.convert("RGBA"), rgba).convert("RGB")

    if ramp(u, 0.36, 0.52) > 0.01:
        a = int(255 * ramp(u, 0.36, 0.52))
        it = text_layer("a Calloway County picture", "special-elite", max(12, int(H * 0.024)),
                        CREAM, (W / 2, H * 0.470), tracking=3, alpha=a)
        img = Image.alpha_composite(img.convert("RGBA"), it).convert("RGB")

    if ramp(u, 0.56, 0.72) > 0.01:
        # these used to sit on the dark road band at 170 alpha and read as dirt
        a = int(232 * ramp(u, 0.56, 0.72))
        lines = ["1974", "16mm \u00b7 pushed one stop"]
        for i, l in enumerate(lines):
            it = text_layer(l, "special-elite", max(10, int(H * 0.021)), CREAM,
                            (W * 0.735, H * (0.845 + 0.040 * i)), tracking=4, alpha=a)
            img = Image.alpha_composite(img.convert("RGBA"), it).convert("RGB")

    if u > 0.90:
        img = Image.blend(img, Image.new("RGB", (W, H), (8, 8, 7)), ease((u - 0.90) / 0.10))
    img = atmos.print_pass(img, int(t * FPS), misreg=(2.4, -1.8), grain=1.2, exposure=1.0)
    return img


def end_card(u: float, t: float) -> Image.Image:
    """The epilogue: one lamp on a black field, and what it was all about."""
    img = Image.new("RGB", (W, H), (10, 12, 11))
    d = ImageDraw.Draw(img)
    # a porch rail and a lamp, drawn in a few flat strokes
    y = H * 0.70
    d.rectangle([0, y, W, y + H * 0.012], fill=(34, 38, 34))
    px = W * 0.5
    d.rectangle([px - 7, y - H * 0.26, px + 7, y], fill=(34, 38, 34))
    # a shade over the bulb
    d.polygon([(px - 54, y - H * 0.285), (px + 54, y - H * 0.285),
               (px + 26, y - H * 0.335), (px - 26, y - H * 0.335)], fill=(44, 48, 42))
    d.rectangle([px - 6, y - H * 0.285, px + 6, y - H * 0.255], fill=(44, 48, 42))
    bulb_y = y - H * 0.255
    img = atmos.glow(img, 0.5, bulb_y / H + 0.012, 0.11, MUSTARD, 0.50 * (0.92 + 0.08 * math.sin(t * 1.1)), soft=2.4)
    img = atmos.glow(img, 0.5, bulb_y / H, 0.030, (255, 248, 226), 1.0)
    # the light falling on the rail below
    img = atmos.glow(img, 0.5, 0.735, 0.13, OCHRE, 0.20, soft=2.0)

    a1 = ease((u - 0.10) / 0.16)
    if a1 > 0.01:
        it = text_layer("Somebody has to keep it lit.", "special-elite", max(13, int(H * 0.033)),
                        CREAM, (W / 2, H * 0.15), anchor="mm", tracking=1, alpha=int(240 * a1))
        img = Image.alpha_composite(img.convert("RGBA"), it).convert("RGB")

    a2 = ease((u - 0.30) / 0.16)
    if a2 > 0.01:
        rows = [
            ("PORCHLIGHT", 0.028, 0.80),
        ]
        it = text_layer("PORCHLIGHT", "shrikhand", max(16, int(H * 0.058)), MUSTARD,
                        (W / 2, H * 0.845), tracking=1, alpha=int(240 * a2))
        sh = text_layer("PORCHLIGHT", "shrikhand", max(16, int(H * 0.058)), (90, 30, 26),
                        (W / 2 + 4, H * 0.845 - 4), tracking=1, alpha=int(240 * a2))
        img = Image.alpha_composite(img.convert("RGBA"), sh)
        img = Image.alpha_composite(img, it).convert("RGB")

    a3 = ease((u - 0.44) / 0.16)
    if a3 > 0.01:
        it = text_layer("nine porches and a radio", "special-elite", max(11, int(H * 0.024)),
                        CREAM, (W / 2, H * 0.900), tracking=2, alpha=int(235 * a3))
        img = Image.alpha_composite(img.convert("RGBA"), it).convert("RGB")

    a4 = ease((u - 0.66) / 0.10)
    if a4 > 0.01:
        it = text_layer("made with the Story Room \u00b7 pictures, words and a score, all rendered",
                        "special-elite", max(8, int(H * 0.0155)), (110, 118, 108),
                        (W / 2, H * 0.962), tracking=1, alpha=int(180 * a4))
        img = Image.alpha_composite(img.convert("RGBA"), it).convert("RGB")

    if u > 0.90:
        img = Image.blend(img, Image.new("RGB", (W, H), (6, 6, 6)), ease((u - 0.90) / 0.10) * 0.9)
    img = atmos.print_pass(img, int(t * FPS) + 7, misreg=(1.6, -1.2), grain=1.1, exposure=0.98)
    return img


# ---------------------------------------------------------------------------
# Frame entry point
# ---------------------------------------------------------------------------

def render_frame(t: float, size=None) -> Image.Image:
    if size is not None and (size[0] != W or size[1] != H):
        set_size(size[0], size[1])
    frame_no = int(round(t * FPS))
    kind, shot, local, u = shot_at(t)
    if kind == "title":
        return title_card(u, t)
    if kind == "end":
        return end_card(u, t)
    return render_shot(shot, u, t, frame_no)
