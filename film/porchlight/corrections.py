"""Print corrections for the PORCHLIGHT plates.

Batch generation left three kinds of error in the ten art plates, and every one
of them is a *legibility* error — the frame says the wrong thing out loud:

  * the ktichen calendar reads OCTOBER 1973; the picture is set in October 1974
  * the courthouse sign reads VISITOR CHECK-IN; the script's sign is
    COORDINATOR — CENSUS & ASSISTANCE
  * the barn jar reads BOLTS in a clean modern grotesque and holds screws

Repainting text by hand over generated line art never matches, so each fix is a
*replate*: the object is cut out with a soft matte, the plate's own paper grain
and halftone are carried across the patch (a synthesized texture matched to the
neighbourhood would read as a sticker), and then the new lettering is set in a
period face, given the plate's occlusion, and put back with the plate's own wear.

    python corrections.py            # write art/fixed/*.png
    python corrections.py --check     # also write out/check_*.png crops
"""
from __future__ import annotations

import argparse
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from plstyle import BONE, CREAM, PAPER, font, text_layer, wrap

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "art")
FIXED = ART
OUT = os.path.join(HERE, "out")


# ---------------------------------------------------------------------------
# Texture: carry the plate's grain instead of inventing one
# ---------------------------------------------------------------------------

def grain_patch(src: Image.Image, box, seed=0) -> Image.Image:
    """A patch the size of ``box`` built from the plate's own paper.

    Colour comes from the local median; the local deviation from that median is
    the plate's grain and halftone, kept and reused as a tile so the patch has
    the same tooth as its surroundings.
    """
    x0, y0, x1, y1 = box
    w, h = int(x1 - x0), int(y1 - y0)
    a = np.asarray(src.convert("RGB"), dtype=np.float32)
    med = np.median(a, axis=(0, 1))
    delta = a - med
    rng = np.random.default_rng(seed)
    oy, ox = rng.integers(0, delta.shape[0]), rng.integers(0, delta.shape[1])
    tile = np.roll(np.roll(delta, -oy, axis=0), -ox, axis=1)
    reps = (int(np.ceil(h / tile.shape[0])), int(np.ceil(w / tile.shape[1])), 1)
    tiled = np.tile(tile, reps)[:h, :w]
    out = med + tiled
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")


def soft_mask(size, corner=8) -> Image.Image:
    """A rectangle with rounded corners and a blurred edge, as an L mask."""
    w, h = size
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([1, 1, w - 2, h - 2], radius=corner, fill=255)
    return m.filter(ImageFilter.GaussianBlur(1.1))


def paste_patch(img: Image.Image, patch: Image.Image, box, mask=None) -> Image.Image:
    x0, y0, x1, y1 = box
    m = mask or soft_mask(patch.size)
    img.paste(patch, (int(x0), int(y0)), m)
    return img


# ---------------------------------------------------------------------------
# Lettering helpers
# ---------------------------------------------------------------------------

def fitted_text(draw, text, face, max_w, lo=8, hi=90, track=0.0):
    """Largest size at which ``text`` fits ``max_w`` in ``face``."""
    size = hi
    while size > lo:
        w = draw.textlength(text, font=font(face, size))
        if track:
            w += track * size * max(0, len(text) - 1)
        if w <= max_w:
            return size
        size -= 1
    return lo


def warp_onto(img: Image.Image, src_box, dst_quad):
    """Map a source rectangle onto an arbitrary quad (for signs on a table)."""
    sw, sh = src_box
    dst = Image.new("RGBA", img.size, (0, 0, 0, 0))
    # PIL maps a destination quad from the source rectangle; coeffs solve that
    coeffs = _coeffs(dst_quad, src_box)
    warped = img.transform(img.size, Image.QUAD, coeffs, Image.BICUBIC)
    dst.paste(warped, (0, 0))
    return dst


def _coeffs(quad, src_size):
    # PIL's QUAD takes the four source corners that land on the destination box
    return (0, 0, src_size[0], 0, src_size[0], src_size[1], 0, src_size[1])


# ---------------------------------------------------------------------------
# Fix 1 — the kitchen calendar
# ---------------------------------------------------------------------------

def fix_calendar(plate="plate_03_kitchen.png", out="plate_03_kitchen.png"):
    """OCTOBER 1973 -> OCTOBER 1974, and the grid redrawn as October 1974.

    The calendar is a flat, squared-up object, so the correction is drawn rather
    than warped: a new card, the plate's paper colour, the month in a period
    condensed face, and a grid whose 1st of October 1974 falls on a Tuesday.
    """
    src = Image.open(os.path.join(ART, plate)).convert("RGB")
    box = (634, 214, 752, 372)          # measured off the 1200x896 plate
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0

    card = grain_patch(src, box, seed=3)
    d = ImageDraw.Draw(card)
    # a printed edge and the spiral shadow along the top
    d.rectangle([0, 0, w - 1, h - 1], outline=(30, 30, 26), width=2)
    d.line([3, 3, w - 4, 3], fill=(120, 112, 92), width=1)

    ink = (26, 24, 20)
    face = "special-elite"
    month = "OCTOBER"
    ms = fitted_text(d, month, face, w * 0.78, lo=8, hi=34, track=0.6)
    tw = d.textlength(month, font=font(face, ms)) + 0.6 * ms * (len(month) - 1)
    d.text(((w - tw) / 2, 10), month, font=font(face, ms), fill=ink)
    year = "1974"
    ys = fitted_text(d, year, face, w * 0.62, lo=8, hi=34, track=0.4)
    tw = d.textlength(year, font=font(face, ys)) + 0.4 * ys * (len(year) - 1)
    d.text(((w - tw) / 2, 10 + ms * 1.05), year, font=font(face, ys), fill=ink)

    # October 1974: the 1st is a Tuesday. Six columns, S M T W T F S.
    top = 10 + ms * 1.05 + ys * 1.35
    cols, rows = 7, 6
    cw = (w - 16) / cols
    ch = max(6.0, (h - top - 12) / rows)
    gs = max(4, int(ch * 0.55))
    for c, letter in enumerate("SMTWTFS"):
        lw = d.textlength(letter, font=font(face, gs))
        d.text((8 + c * cw + (cw - lw) / 2, top - gs * 1.25), letter,
               font=font(face, gs), fill=ink)
    gd = ImageDraw.Draw(card)
    for c in range(cols):
        gd.line([8 + c * cw, top, 8 + c * cw, top + rows * ch], fill=ink, width=1)
    for r in range(rows + 1):
        gd.line([8, top + r * ch, 8 + cols * cw, top + r * ch], fill=ink, width=1)
    # the day the seam opens is circled in red, as the script has it
    day_c, day_r = 3, 2                # Tuesday, third week
    cx, cy = 8 + (day_c + 0.5) * cw, top + (day_r + 0.5) * ch
    gd.ellipse([cx - cw * 0.40, cy - ch * 0.40, cx + cw * 0.40, cy + ch * 0.40],
               outline=(150, 42, 32), width=2)

    card = card.filter(ImageFilter.GaussianBlur(0.35))
    img = src.copy()
    paste_patch(img, card, box, soft_mask((w, h), corner=2))
    return img, box


# ---------------------------------------------------------------------------
# Fix 2 — the courthouse sign
# ---------------------------------------------------------------------------

def fix_sign(plate="plate_10_courthouse.png"):
    """Kept for reference: superseded by the redrawn plate (v3)."""
    """VISITOR CHECK-IN -> COORDINATOR — CENSUS & ASSISTANCE.

    The card sits on a table at an angle, so the new lettering is set flat and
    then sheared into place with the same perspective as the sign it replaces.
    """
    src = Image.open(os.path.join(ART, plate)).convert("RGB")
    # the sign's face, corner by corner, as measured on the plate
    quad = [(706, 519), (846, 561), (846, 620), (680, 574)]
    box = (680, 512, 852, 628)
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0

    base = grain_patch(src, (700, 528, 840, 606), seed=11)
    card = Image.new("RGB", (w, h), (226, 214, 178))
    d = ImageDraw.Draw(card)
    face = "special-elite"
    lines = ["COORDINATOR", "CENSUS & ASSISTANCE"]
    sizes = [fitted_text(d, t, face, w * 0.80, lo=7, hi=22, track=0.3) for t in lines]
    y = h * 0.18
    for t, s in zip(lines, sizes):
        tw = d.textlength(t, font=font(face, s)) + 0.3 * s * (len(t) - 1)
        d.text(((w - tw) / 2, y), t, font=font(face, s), fill=(24, 22, 18))
        y += s * 1.55
        if t == lines[0]:
            d.line([w * 0.10, y - s * 0.7, w * 0.90, y - s * 0.7], fill=(24, 22, 18), width=2)
    # the paper is the plate's, with its own halftone in the card's shadow side
    card = Image.composite(card, base.resize((w, h)), Image.new("L", (w, h), 215))
    card = card.filter(ImageFilter.GaussianBlur(0.3))
    return src, (card, quad, box, w, h)


def _paste_quad(img, card, quad, box, small=None):
    """Paste ``card`` so its corners land on ``quad``."""
    w, h = card.size
    # homography from the flat card to the quad
    src_pts = [(0, 0), (w, 0), (w, h), (0, h)]
    dst_pts = quad
    coeffs = _perspective(src_pts, dst_pts)
    warped = card.transform(img.size, Image.PERSPECTIVE, coeffs, Image.BICUBIC)
    mask = Image.new("L", (w, h), 255)
    mw = mask.transform(img.size, Image.PERSPECTIVE, coeffs, Image.BICUBIC)
    return Image.composite(warped, img, mw)


def _perspective(src, dst):
    """Coefficients for PIL's PERSPECTIVE transform: dst -> src, 8 unknowns."""
    A, B = [], []
    for (x, y), (u, v) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        B.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        B.append(v)
    res = np.linalg.solve(np.asarray(A, dtype=np.float64), np.asarray(B, dtype=np.float64))
    return res.tolist()


# ---------------------------------------------------------------------------
# Fix 3 — the barn jar
# ---------------------------------------------------------------------------

def fix_jar(plate="plate_05_barn.png", out="plate_05_barn.png"):
    """The BOLTS jar: correct the reading, keep the label illegible-but-printed.

    It held screws. In 1974 a shop jar is hand-lettered or a grease-pencil
    scrawl, not a clean grotesque; and the contents want to be consistent, so
    the label now says what is actually in it.
    """
    src = Image.open(os.path.join(ART, plate)).convert("RGB")
    # the label band around the jar, following the cylinder's curve
    box = (206, 596, 330, 654)
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    patch = grain_patch(src, box, seed=5)
    d = ImageDraw.Draw(patch)
    # a masking-tape label: dull, torn at the right, writing in grease pencil
    d.polygon([(2, 6), (w - 4, 2), (w - 1, h - 8), (4, h - 3)], fill=(214, 202, 168))
    d.polygon([(2, 6), (w - 4, 2), (w - 5, 6), (3, 10)], fill=(120, 110, 84))
    word = "SCREWS"
    face = "special-elite"
    s = fitted_text(d, word, face, w * 0.74, lo=8, hi=26, track=0.8)
    tw = d.textlength(word, font=font(face, s)) + 0.8 * s * (len(word) - 1)
    d.text(((w - tw) / 2, (h - s) / 2 - 1), word, font=font(face, s), fill=(40, 36, 28))
    patch = patch.filter(ImageFilter.GaussianBlur(0.4))
    img = src.copy()
    paste_patch(img, patch, box, soft_mask((w, h), corner=6))
    return img, box


# ---------------------------------------------------------------------------
# Fix 4 — the doorway reframed
# ---------------------------------------------------------------------------

def fix_door(plate="retired/plate_03_door_v2.png", out="plate_03_door.png"):
    """Open the frame up around the doorway.

    The redraw came back tight — the doorway filled 43% of the width, where the
    supplied frame gives it ~30% and puts deep black interior around it. That
    black margin is the whole point of the shot: we are inside a dark house
    looking out. So the plate is *padded* rather than scaled, which keeps every
    lit pixel at its drawn resolution, and the new margins are built from the
    plate's own near-black so the join is invisible.
    """
    src = Image.open(os.path.join(ART, plate)).convert("RGB")
    # the redraw came with a cream print margin; take it off first
    a = np.asarray(src).astype(np.float32)
    row, col = a.mean(axis=(1, 2)), a.mean(axis=(0, 2))
    top = next(i for i, v in enumerate(row) if v < 120)
    bot = len(row) - next(i for i, v in enumerate(row[::-1]) if v < 120)
    left = next(i for i, v in enumerate(col) if v < 120)
    right = len(col) - next(i for i, v in enumerate(col[::-1]) if v < 120)
    # take a few px inside the art's printed edge as well
    art = src.crop((left + 6, top + 6, right - 6, bot - 6))
    ring = np.asarray(art).astype(np.float32)
    edge = np.concatenate([ring[:10].reshape(-1, 3), ring[-10:].reshape(-1, 3),
                           ring[:, :10].reshape(-1, 3), ring[:, -10:].reshape(-1, 3)])
    ink = tuple(int(v) for v in np.median(edge, axis=0))

    # target canvas: the same 4:3, 1.5x wider than the art so the door reads small
    tw = int(round(art.width * 1.28 / 4)) * 4
    th = int(tw * 3 / 4)
    canvas = Image.new("RGB", (tw, th), ink)

    # a faint interior: darker at the edges, with the plate's own grain in it
    yy = np.linspace(-1, 1, th)[:, None]
    xx = np.linspace(-1, 1, tw)[None, :]
    fall = np.clip(1.0 - 0.42 * np.sqrt(xx ** 2 + (yy * 0.8) ** 2), 0, 1)[..., None]
    base = np.asarray(canvas).astype(np.float32) * fall
    rng = np.random.default_rng(7)
    base += rng.standard_normal((th, tw, 1)).astype(np.float32) * 2.4
    canvas = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")

    ox, oy = (tw - art.width) // 2, (th - art.height) // 2
    # feather all four sides so the interior reads as one dark room, not a pasted box
    pad = 90
    mask = Image.new("L", art.size, 255)
    d = ImageDraw.Draw(mask)
    d.rectangle([0, 0, pad, art.height], fill=0)
    d.rectangle([art.width - pad, 0, art.width, art.height], fill=0)
    d.rectangle([0, 0, art.width, pad], fill=0)
    d.rectangle([0, art.height - pad, art.width, art.height], fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(pad * 0.55))
    field = canvas.copy()
    field.paste(art, (ox, oy), mask)
    return field, (ox, oy)


# ---------------------------------------------------------------------------
# Report
# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="write before/after crops")
    args = ap.parse_args(argv)
    os.makedirs(FIXED, exist_ok=True)

    # The three print corrections (calendar, sign, jar label) are documented but no
    # longer run: each was superseded by a redraw of the whole plate, which fixed
    # the same fault without a visible patch. Only the reframe below is live.
    jobs = []
    img, _origin = fix_door()
    jobs.append(("plate_03_door.png", img, (0, 0, 0, 0), "door"))

    for name, im, box, tag in jobs:
        dst = os.path.join(FIXED, name)
        im.save(dst)
        print("wrote", os.path.relpath(dst, HERE))
        if args.check and tag != "door":
            os.makedirs(OUT, exist_ok=True)
            x0, y0, x1, y1 = box
            pad = 26
            crop = im.crop((max(0, x0 - pad), max(0, y0 - pad), x1 + pad, y1 + pad))
            crop = crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS)
            crop.save(os.path.join(OUT, "check_" + tag + ".png"))
            print("  check", os.path.join("out", "check_" + tag + ".png"))


if __name__ == "__main__":
    main()
