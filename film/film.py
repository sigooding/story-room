"""THE LANTERN KEEPER — a film built from still plates on a rostrum camera.

Frames are composed here: camera move over the generated plate, animated
light and weather, captions, then a print/telecine pass and gate texture.
"""

from __future__ import annotations

import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from engine import Studio
from engine.engrave import engrave
from engine.studio import font
from style import (
    clamp01, ease, ease_in, ease_out, ease_in_out, pulse, paste_alpha, text_layer,
    INK, TEAL_DEEP, TEAL, GOLD, BUTTER, CREAM, RUST, BRICK, PAPER, NIGHT,
)
import light
import cards
from shots import SHOTS, TITLE_DUR, END_DUR, DURATION, shot_at

W, H = 1280, 960
BASE_W, BASE_H = 1280, 960
FPS = 24
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art")

STUDIO = Studio(
    W, H, fps=FPS, seed=1974,
    pal={
        "paper": PAPER, "cream": CREAM, "butter": BUTTER, "gold": GOLD, "rust": RUST,
        "brick": BRICK, "jar": (150, 140, 96), "avocado": (128, 130, 68), "moss": (96, 110, 64),
        "pine": (48, 84, 66), "teal": TEAL, "lagoon": TEAL_DEEP, "midnight": (26, 48, 58),
        "ink": INK, "plum": (92, 56, 70), "rose": (206, 118, 92), "skin": (226, 176, 130),
        "skin-shade": (196, 132, 96),
    },
    register=1.0, weave=1.0, grain=1.0,
)

PLATES: dict[str, Image.Image] = {}


def set_size(w: int, h: int):
    """Change delivery size (and therefore every composition) between renders."""
    global W, H, STUDIO, PLATES
    W, H = w, h
    PLATES = {}
    STUDIO = Studio(
        W, H, fps=FPS, seed=1974,
        pal=STUDIO.pal,
        register=1.0, weave=1.0, grain=1.0,
    )


def source_size() -> tuple[int, int]:
    """Work at twice the delivery size so any reasonable dolly stays sharp."""
    k = 2.0 if max(W, H) <= 2048 else 1.55
    return int(W * k), int(H * k)


def plate(src: str) -> Image.Image:
    if src not in PLATES:
        p = os.path.join(ART, f"plate_{src}.png")
        im = Image.open(p).convert("RGB")
        sw, sh = source_size()
        # keep the 4:3 artwork, but give the camera room on every side
        scale = max(sw / im.width, sh / im.height)
        im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        PLATES[src] = im
    return PLATES[src]


# ---------------------------------------------------------------------------
# Camera
# ---------------------------------------------------------------------------


def camera_frame(src: str, cam, u: float) -> Image.Image:
    """Rostrum move: a crop window that eases across the plate, then a
    slight lens soften so the artwork breathes like photographed cels."""
    img = plate(src)
    pw, ph = img.size
    kind = cam[0]
    if kind == "static":
        z = cam[1]
        ax = cam[2] if len(cam) > 2 else 0.5
        ay = cam[3] if len(cam) > 3 else 0.5
    elif kind in ("push", "pull"):
        _, z0, z1, ax, ay = cam
        e = ease_in_out(u)
        z = z0 + (z1 - z0) * e
    elif kind == "pan":
        _, z, ax0, ay0, ax1, ay1_ = cam
        e = ease_in_out(u)
        ax = ax0 + (ax1 - ax0) * e
        ay = ay0 + (ay1_ - ay0) * e
        z = z
    else:
        z = 1.0
        ax = ay = 0.5

    if kind in ("push", "pull"):
        ax = cam[3] if len(cam) > 3 else 0.5
        ay = cam[4] if len(cam) > 4 else 0.5

    # z is relative to "cover the frame". z > 1 pushes in; z < 1 pulls back
    # and reveals more of the sheet, down to the full plate.
    cover = max(pw / W, ph / H)
    base_scale = cover * z
    cw, ch = W / base_scale, H / base_scale
    cw = min(cw, pw)
    ch = min(ch, ph)
    cx, cy = ax * pw, ay * ph
    cw = min(cw, pw)
    ch = min(ch, ph)
    x0 = min(max(0, cx - cw / 2), pw - cw)
    y0 = min(max(0, cy - ch / 2), ph - ch)
    box = (x0, y0, x0 + cw, y0 + ch)
    out = img.resize((W, H), Image.LANCZOS, box=box)
    # a whisper of lens softness + an edge falloff
    out = out.filter(ImageFilter.GaussianBlur(0.55))
    return out


# ---------------------------------------------------------------------------
# Captions
# ---------------------------------------------------------------------------


def caption_alpha(local: float, dur: float) -> float:
    in_a = ease(local / 0.45) if local < 0.45 else 1.0
    out_a = 1.0 - ease((local - (dur - 0.55)) / 0.55) if local > dur - 0.55 else 1.0
    return max(0.0, min(in_a, out_a))


def draw_caption(frame: Image.Image, s: str, local: float, dur: float, shot_id: str):
    if not s:
        return frame
    a = caption_alpha(local, dur, )
    if a <= 0.01:
        return frame
    f = font("special-elite", 33)
    pad_x, pad_y = 34, 16
    tmp = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    tw = tmp.textlength(s, font=f)
    box_w, box_h = int(tw + pad_x * 2), 66
    box = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bx0 = (W - box_w) / 2
    by0 = H - 118
    d = ImageDraw.Draw(box)
    # a slightly irregular ink slab, like a letterpress block
    d.rounded_rectangle([bx0, by0, bx0 + box_w, by0 + box_h], radius=4, fill=(*TEAL_DEEP, int(215 * a)))
    d.line([(bx0 + 6, by0 + box_h - 5), (bx0 + box_w - 8, by0 + box_h - 5)], fill=(*GOLD, int(150 * a)), width=2)
    txt = text_layer(W, H, s, "special-elite", 33, CREAM, (W / 2, by0 + box_h / 2 + 1), anchor="mm", alpha=int(245 * a))
    box.alpha_composite(txt)
    return Image.alpha_composite(frame.convert("RGBA"), box)


# ---------------------------------------------------------------------------
# Shot composite
# ---------------------------------------------------------------------------


def render_shot(shot: dict, u: float, t_global: float) -> Image.Image:
    fid = shot["id"]
    local = u * shot["dur"]
    frame = camera_frame(shot["src"], shot["camera"], u)
    frame = frame.convert("RGBA")

    fx = shot["fx"]
    # --- light
    if fx.get("glow") or fx.get("brightness"):
        phase = sum(ord(c) for c in fid) % 100
        frame = light.apply_glows(frame, shot["src"], t_global, local, phase=phase)
    if fx.get("rings"):
        x, y, r = fx["rings"]
        frame = light.sun_halo_rings(frame, x, y, r * W, local)
    if fx.get("glitter"):
        y0, y1, inten = fx["glitter"]
        frame = light.sea_glitter(frame, y0 * H, y1 * H, local, inten)
    # --- weather
    if fx.get("wind"):
        frame = light.wind(frame, local, fx["wind"])
    if fx.get("rain"):
        frame = light.rain(frame, local, fx["rain"])
    if fx.get("lightning"):
        # a couple of hits, timed rather than random per frame
        hits = [1.6, 4.4, 6.3, 9.7, 11.2]
        s = 0.0
        seed = 3
        for i, ht in enumerate(hits):
            d = local - ht
            if 0 <= d < 0.16:
                s = 1.0 - d / 0.16
                seed = i + 3
        if s > 0 and fx["lightning"] > 0:
            frame = light.lightning(frame, s * fx["lightning"], seed=seed)
    if fx.get("embers"):
        x0, y0, x1, y1 = fx["embers"]
        frame = light.fireflies(frame, local, (x0 * W, y0 * H, x1 * W, y1 * H), n=30)
    if fx.get("blink"):
        frame = light.window_blink(frame, shot["src"], local, t_global)

    # --- caption
    if shot.get("caption"):
        frame = draw_caption(frame, shot["caption"], local, shot["dur"], fid)

    # --- exposure envelope at the head/tail of a shot
    fi = shot.get("fade_in", 0.0)
    a = 1.0
    if fi > 0:
        a *= ease(local / fi)
    # the last fifth of a second dips a little, so cuts feel spliced
    remain = shot["dur"] - local
    if remain < 0.22:
        a *= 0.15 + 0.85 * ease(remain / 0.22)
    # and the very first frames come up from black unless the shot declares
    # its own fade; a cut that lands on a fade_in gets no second dip
    if fi <= 0 and local < 0.14:
        a *= 0.35 + 0.65 * ease(local / 0.14)
    if a < 0.999:
        ink = Image.new("RGBA", (W, H), (*INK, 255))
        frame = Image.blend(ink, frame.convert("RGBA"), max(0.0, a))

    return frame.convert("RGB")


def render_title(t_global: float, u: float) -> Image.Image:
    img = cards.title_card(u).convert("RGBA")
    # the printed sun breathes very slightly, as if the stock were lit from behind
    breath = 0.075 + 0.02 * math.sin(t_global * 1.1)
    halo = light.glow_layer(W, H, 0.5, 0.435, 0.34, (255, 214, 130), breath, softness=1.2)
    img = Image.alpha_composite(img, halo)
    return img.convert("RGB")


def render_end(t_global: float, u: float) -> Image.Image:
    return cards.end_card(u).convert("RGB")


# ---------------------------------------------------------------------------
# Print / telecine pass
# ---------------------------------------------------------------------------


def finish(frame: Image.Image, fid: str, frame_no: int) -> Image.Image:
    mreg = {
        "01_cliff": (1.6, -1.0), "02_lantern": (1.2, -0.8), "03_walk": (1.4, -0.9),
        "04_storm": (1.8, -1.2), "05_dark": (1.2, -0.8), "06_whale": (1.5, -1.0),
        "07_town": (1.3, -0.9), "08_dawn": (1.4, -0.9), "09_bedroom": (1.3, -0.9),
        "10_lighthouse": (1.4, -1.0), "11_beam": (1.2, -0.8), "12_ship": (1.5, -1.0),
    }.get(fid, (1.0, -0.7))
    gauge = 1.0
    grain = 0.85
    if fid in ("04_storm", "05_dark", "06_whale", "07_town"):
        grain = 1.0
    out = STUDIO.print_pass(
        frame,
        paper_feather=0,
        misreg=mreg,
        frame_seed=frame_no,
        grain=grain,
        ink_bleed=0.6,
        ghost=(1.8, -1.3),
    )
    return out
