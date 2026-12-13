"""THE WAR OF THE WORLDS — the picture.

A rostrum camera over twelve illustrated plates; light, steam, smoke, the
projector beam and dust are drawn per frame; the whole thing is printed and
pushed a stop on the way out.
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
from shots import PLATES, SHOTS, TITLE_DUR, END_DUR, DURATION, shot_at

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
    if "glow" in fx:
        g = fx["glow"]
        if len(g) >= 5:
            colour = {"rust": RUST, "cyan": (150, 220, 220),
                      "mustard": MUSTARD}.get(g[4], MUSTARD)
            strength = g[3]
        else:
            colour, strength = MUSTARD, g[3]
        frame = atmos.glow(frame, g[0], g[1], g[2], colour, strength, soft=2.2)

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
    if "heatray" in fx:
        hx0, hy0, hx1, hy1, hs = fx["heatray"]
        frame = atmos.heatray(frame, local, hx0, hy0, hx1, hy1, hs)

    # --- weather
    if "rain" in fx:
        region = fx.get("rain_region", (0.0, 0.0, 1.0, 1.0))
        frame = atmos.rain(frame, local, fx["rain"], region=region)
    if "puddle" in fx:
        x0, y0, x1, y1, amt = fx["puddle"]
        frame = atmos.rain_puddle_shimmer(frame, local, x0, y0, x1, y1, amt)
    if "steam" in fx:
        sx, sy, sr, sa = fx["steam"]
        frame = atmos.steam(frame, local, sx, sy, sr, sa)
    if "smoke" in fx:
        sx, sy, sw, sh = fx["smoke"]
        frame = atmos.smoke(frame, local, sx, sy, sw, sh)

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


def _bg_card(seed=1978):
    """A printed card ground: a suburban street at dusk, a distant tripod."""
    m = mattes()
    rng = np.random.default_rng(seed)
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # sky bands
    d.rectangle([0, 0, W, H * 0.60], fill=(206, 182, 142))
    for i in range(9):
        y = H * (0.04 + i * 0.052)
        d.rectangle([0, y, W, y + H * 0.009], fill=(196, 168, 122))
        d.rectangle([0, y + H * 0.009, W, y + H * 0.011], fill=(214, 190, 148))

    # a low, pale disc: not quite a sun, not quite a lamp
    cx, cy, r = W * 0.76, H * 0.40, H * 0.13
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(222, 196, 142))
    d.ellipse([cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78], fill=(232, 206, 160))
    for k, w in ((1.22, 4), (1.40, 2)):
        d.ellipse([cx - r * k, cy - r * k, cx + r * k, cy + r * k], outline=(196, 148, 74), width=w)

    # flat clouds
    for i in range(4):
        y = H * (0.12 + i * 0.085)
        x = W * (0.04 + 0.22 * i) + rng.uniform(-24, 24)
        L = rng.uniform(W * 0.20, W * 0.34)
        d.rounded_rectangle([x, y, x + L, y + H * 0.016], radius=6, fill=(204, 172, 118))

    # distant tree line
    d.rectangle([0, H * 0.585, W, H * 0.615], fill=(66, 82, 58))
    for i in range(26):
        x = W * i / 26
        h = H * (0.018 + 0.022 * abs(math.sin(i * 1.7)))
        d.ellipse([x - W * 0.012, H * 0.60 - h, x + W * 0.012, H * 0.60 + h * 0.4], fill=(58, 72, 50))

    # a row of three semis, slightly out of register
    for k in range(3):
        x0 = W * (0.06 + k * 0.30)
        w = W * 0.25
        h = H * 0.24
        d.rectangle([x0, H * 0.60 - h, x0 + w, H * 0.60], fill=(74, 86, 58))
        d.polygon([(x0 - 12, H * 0.60 - h), (x0 + w / 2, H * 0.60 - h - H * 0.075),
                   (x0 + w + 12, H * 0.60 - h)], fill=(58, 66, 48))
        for wx in (x0 + w * 0.20, x0 + w * 0.70):
            d.rectangle([wx, H * 0.60 - h * 0.72, wx + w * 0.10, H * 0.60 - h * 0.30], fill=(196, 176, 122))
        d.rectangle([x0 + w * 0.45, H * 0.60 - h * 0.48, x0 + w * 0.55, H * 0.60], fill=(42, 48, 42))

    # pavement and road
    d.rectangle([0, H * 0.60, W, H], fill=(128, 138, 116))
    d.rectangle([0, H * 0.60, W, H * 0.612], fill=(104, 114, 94))
    d.polygon([(W * 0.02, H), (W * 0.98, H), (W * 0.72, H * 0.60), (W * 0.28, H * 0.60)], fill=(70, 78, 74))

    # a street lamp, and a distant tripod on the green
    px, py = W * 0.17, H * 0.60
    d.rectangle([px - 5, py - H * 0.20, px + 5, py], fill=(34, 38, 34))
    d.rectangle([px - 17, py - H * 0.212, px + 17, py - H * 0.20], fill=(34, 38, 34))
    img = atmos.glow(img, 0.17, 0.595, 0.055, MUSTARD, 0.85)
    img = atmos.glow(img, 0.17, 0.592, 0.018, (255, 246, 220), 1.0)

    # the distant machine: three legs, a body, a projector arm
    tx, ty = W * 0.79, H * 0.565
    d.line([(tx - 26, ty), (tx - 34, ty + H * 0.055)], fill=(24, 22, 20), width=3)
    d.line([(tx, ty), (tx, ty + H * 0.06)], fill=(24, 22, 20), width=3)
    d.line([(tx + 26, ty), (tx + 34, ty + H * 0.055)], fill=(24, 22, 20), width=3)
    d.rectangle([tx - 16, ty - H * 0.055, tx + 16, ty + 2], fill=(38, 36, 32))
    d.polygon([(tx + 14, ty - 4), (tx + 58, ty - 18), (tx + 58, ty - 12), (tx + 14, ty + 2)], fill=(38, 36, 32))
    d.ellipse([tx + 54, ty - 18, tx + 62, ty - 12], fill=(232, 216, 178))
    img = atmos.glow(img, 0.79, 0.565, 0.025, (232, 216, 178), 0.55)
    return img


def _title_line(img, text, y, size, alpha=255):
    """A two-pass print: a rust shadow, then the cream ink."""
    if alpha <= 0:
        return img
    sh = text_layer(text, "shrikhand", size, RUST, (W / 2 + 6, y - 5),
                    alpha=int(alpha * 0.85))
    it = text_layer(text, "shrikhand", size, CREAM, (W / 2, y), alpha=alpha)
    img = Image.alpha_composite(img.convert("RGBA"), sh)
    img = Image.alpha_composite(img, it)
    return img


def title_card(u: float, t: float) -> Image.Image:
    """The title, built beat by beat over a printed suburban street."""
    key = ("title", W, H)
    if key not in _CARD_CACHE:
        _CARD_CACHE[key] = _bg_card()
    img = _CARD_CACHE[key].copy()

    # a slow bloom on the horizon
    img = atmos.glow(img, 0.76, 0.40, 0.26 + 0.02 * math.sin(t * 0.9),
                     MUSTARD, 0.16 + 0.05 * math.sin(t * 1.3))

    # a printed sky band slides in to carry the title
    band_a = ease((u - 0.05) / 0.10) * (1 - ease((u - 0.94) / 0.14))
    if band_a > 0.01:
        band = Image.new("RGB", (W, H), (16, 22, 22))
        img = Image.blend(img, band, 0.58 * band_a)

    # the title is pulled down through a mask, like an optical printer
    reveal = ramp(u, 0.12, 0.38)
    if reveal > 0.01:
        size1 = int(H * 0.115)
        size2 = int(H * 0.092)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        layer = _title_line(layer, "THE WAR", H * 0.36, size1)
        layer = _title_line(layer, "OF THE WORLDS", H * 0.47, size2)
        arr = np.asarray(layer, dtype=np.float32).copy()
        cut = int(H * (0.30 + 0.34 * (1 - reveal)))
        arr[:cut, :, 3] = 0
        rgba = Image.fromarray(arr.astype(np.uint8), "RGBA")
        img = Image.alpha_composite(img.convert("RGBA"), rgba).convert("RGB")

    if ramp(u, 0.42, 0.54) > 0.01:
        a = int(235 * ramp(u, 0.42, 0.54))
        it = text_layer("a Linden Road reconstruction", "special-elite",
                        max(12, int(H * 0.024)), CREAM, (W / 2, H * 0.545),
                        tracking=3, alpha=a)
        img = Image.alpha_composite(img.convert("RGBA"), it).convert("RGB")

    if ramp(u, 0.58, 0.74) > 0.01:
        a = int(232 * ramp(u, 0.58, 0.74))
        lines = ["1978", "16mm \u00b7 pushed one stop"]
        for i, l in enumerate(lines):
            it = text_layer(l, "special-elite", max(10, int(H * 0.021)), CREAM,
                            (W * 0.735, H * (0.845 + 0.040 * i)), tracking=4, alpha=a)
            img = Image.alpha_composite(img.convert("RGBA"), it).convert("RGB")

    if u > 0.90:
        img = Image.blend(img, Image.new("RGB", (W, H), (8, 8, 7)),
                          ease((u - 0.90) / 0.10))
    img = atmos.print_pass(img, int(t * FPS), misreg=(2.4, -1.8), grain=1.2, exposure=1.0)
    return img


def end_card(u: float, t: float) -> Image.Image:
    """The epilogue: one lamp on a black field, and the line about the microbes."""
    img = Image.new("RGB", (W, H), (10, 12, 11))
    d = ImageDraw.Draw(img)
    y = H * 0.70
    d.rectangle([0, y, W, y + H * 0.012], fill=(34, 38, 34))
    px = W * 0.50
    d.rectangle([px - 7, y - H * 0.26, px + 7, y], fill=(34, 38, 34))
    d.polygon([(px - 54, y - H * 0.285), (px + 54, y - H * 0.285),
               (px + 26, y - H * 0.335), (px - 26, y - H * 0.335)], fill=(44, 48, 42))
    d.rectangle([px - 6, y - H * 0.285, px + 6, y - H * 0.255], fill=(44, 48, 42))
    bulb_y = y - H * 0.255
    img = atmos.glow(img, 0.5, bulb_y / H + 0.012, 0.11,
                     MUSTARD, 0.50 * (0.92 + 0.08 * math.sin(t * 1.1)), soft=2.4)
    img = atmos.glow(img, 0.5, bulb_y / H, 0.030, (255, 248, 226), 1.0)
    img = atmos.glow(img, 0.5, 0.735, 0.13, OCHRE, 0.20, soft=2.0)

    a1 = ease((u - 0.08) / 0.16)
    if a1 > 0.01:
        it = text_layer("THE WAR OF THE WORLDS", "shrikhand",
                        max(14, int(H * 0.042)), MUSTARD,
                        (W / 2, H * 0.15), anchor="mm", tracking=1, alpha=int(240 * a1))
        img = Image.alpha_composite(img.convert("RGBA"), it).convert("RGB")
        it = text_layer("a Linden Road picture", "special-elite",
                        max(11, int(H * 0.023)), CREAM,
                        (W / 2, H * 0.215), tracking=3, alpha=int(235 * a1))
        img = Image.alpha_composite(img.convert("RGBA"), it).convert("RGB")

    a2 = ease((u - 0.28) / 0.16)
    if a2 > 0.01:
        lines = ["The invaders were not defeated by armies.",
                 "They were defeated by microbes."]
        for i, l in enumerate(lines):
            it = text_layer(l, "special-elite", max(13, int(H * 0.031)),
                            CREAM, (W / 2, H * (0.36 + 0.075 * i)),
                            anchor="mm", tracking=1, alpha=int(238 * a2))
            img = Image.alpha_composite(img.convert("RGBA"), it).convert("RGB")

    if u > 0.90:
        img = Image.blend(img, Image.new("RGB", (W, H), (6, 6, 6)),
                          ease((u - 0.90) / 0.10) * 0.9)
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
