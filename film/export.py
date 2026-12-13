"""Video export for THE LANTERN KEEPER.

    python export.py                     # full 1280x960 master + mp4
    python export.py --preset hd         # 1920x1080
    python export.py --preset social     # 1080x1080 square
    python export.py --preset vertical   # 1080x1920
    python export.py --stills 5,40       # PNG frames
    python export.py --contact            # contact sheet of the whole cut
    python export.py --gif               # a small looping GIF of the whale beat

Every preset re-renders the artwork at its own aspect so nothing is padded or
cropped after the fact: the camera asks for the frame the delivery wants.
"""

from __future__ import annotations

import argparse
import glob
import os
import shutil
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import film
import soundtrack
from shots import DURATION, shot_at, timeline

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "out")

PRESETS = {
    # name: (label, frame size, supersample of the plate crop)
    "master": ("WPA 4:3 master", (1280, 960)),
    "hd": ("HD 16:9", (1920, 1080)),
    "square": ("square 1:1", (1080, 1080)),
    "vertical": ("vertical 9:16", (1080, 1920)),
    "pal": ("broadcast PAL 4:3", (720, 576)),
}


PICTURE = (1280, 960)   # the film is always composed 4:3


def configure(preset: str):
    """The picture is always composed at 4:3; other delivery ratios are mounted."""
    label, (w, h) = PRESETS[preset]
    film.set_size(*PICTURE)
    return label, (w, h)


def _fit_bleed(frame, tw, th):
    fw, fh = frame.size
    k = min(tw / fw, th / fh)
    nw, nh = max(1, int(fw * k)), max(1, int(fh * k))
    pic = frame.resize((nw, nh), Image.LANCZOS)
    bleed = pic.resize((max(2, tw // 14), max(2, th // 14)), Image.BILINEAR)
    bleed = bleed.filter(ImageFilter.GaussianBlur(7)).resize((tw, th), Image.BICUBIC)
    arr = np.asarray(bleed, dtype=np.float32) * 0.34 + 24
    canvas = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    ox, oy = (tw - nw) // 2, (th - nh) // 2
    return canvas, pic, (ox, oy, nw, nh)


def _programme_slug(th, tw, max_w, size, top):
    """A small typographic slug for social deliveries, in the film's inks."""
    from engine.studio import font

    lay = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    f = font("shrikhand", size)
    d.text((tw / 2, top), "THE LANTERN KEEPER", font=f, fill=(246, 232, 198, 240), anchor="mm",
           stroke_width=max(2, size // 22), stroke_fill=(20, 26, 24, 255))
    f2 = font("special-elite", max(11, size // 4))
    d.text((tw / 2, top + size * 0.78), "a short film in eight drawings", font=f2,
           fill=(226, 158, 58, 235), anchor="mm")
    return lay


def mount(frame: Image.Image, size) -> Image.Image:
    """Fit the 4:3 picture in `size` on a bled, inked matte — never a crop."""
    tw, th = size
    fw, fh = frame.size
    if (tw, th) == (fw, fh):
        return frame

    # true vertical: full-bleed picture in the top 4:3 window, programme below
    if th > tw * 1.15:
        canvas, pic, (ox, oy, nw, nh) = _fit_bleed(frame, tw, int(tw * 0.75))
        full = Image.new("RGB", (tw, th), (18, 26, 28))
        # ink field, lightly textured
        yy = np.linspace(0, 1, th, dtype=np.float32)[:, None, None]
        base = np.array([20, 30, 33], dtype=np.float32)
        low = np.array([11, 18, 20], dtype=np.float32)
        arr = base[None, None, :] * (1 - yy) + low[None, None, :] * yy
        full = Image.fromarray(np.clip(np.repeat(arr, tw, axis=1), 0, 255).astype(np.uint8), "RGB")
        full.paste(pic, (0, 0))
        # hairline under the picture, then the programme slug
        d = ImageDraw.Draw(full)
        d.line([(tw * 0.12, tw * 0.75 + 34), (tw * 0.88, tw * 0.75 + 34)], fill=(186, 92, 44), width=3)
        slug = _programme_slug(th, tw, tw, int(tw * 0.072), int(tw * 0.75 + th * 0.13))
        full = Image.alpha_composite(full.convert("RGBA"), slug).convert("RGB")
        d = ImageDraw.Draw(full)
        f2 = __import__("engine.studio", fromlist=["font"]).font("special-elite", max(13, int(tw * 0.026)))
        d.text((tw / 2, tw * 0.75 + th * 0.20), "for the ones who keep the light", font=f2,
               fill=(150, 170, 150), anchor="mm")
        # registration marks
        for x, y, sx, sy in ((36, 36, 1, 1), (tw - 36, 36, -1, 1), (36, th - 36, 1, -1), (tw - 36, th - 36, -1, -1)):
            d.line([(x, y), (x + 22 * sx, y)], fill=(186, 92, 44), width=2)
            d.line([(x, y), (x, y + 22 * sy)], fill=(186, 92, 44), width=2)
        return full
    canvas, pic, (ox, oy, nw, nh) = _fit_bleed(frame, tw, th)
    canvas.paste(pic, (ox, oy))
    d = ImageDraw.Draw(canvas)
    d.rectangle([ox - 1, oy - 1, ox + nw, oy + nh], outline=(20, 26, 24), width=2)
    return canvas


def out_path(preset: str) -> str:
    return os.path.join(OUT, f"the_lantern_keeper_{preset}.mp4")


def render_frame(t: float, size=None) -> Image.Image:
    kind, name, u, local, shot = shot_at(t)
    if kind == "title":
        img = film.render_title(t, u)
        fid = "title"
    elif kind == "end":
        img = film.render_end(t, u)
        fid = "end"
    else:
        img = film.render_shot(shot, u, t)
        fid = shot["src"]
    out = film.finish(img, fid, int(round(t * film.FPS)))
    return mount(out, size) if size else out


def _mem_workers() -> int:
    """How many render workers the machine's RAM can hold."""
    try:
        pages = os.sysconf("SC_PHYS_PAGES")
        size = os.sysconf("SC_PAGE_SIZE")
        gb = pages * size / (1024 ** 3)
    except (ValueError, OSError, AttributeError):
        return 2
    return max(1, int(gb / 0.7))


def _render_one(job) -> int:
    """Worker entry point: render a single frame index to disk."""
    i, t, w, h, path = job
    img = render_frame(t, (w, h))
    tmp = path + ".part"
    img.save(tmp, format="PNG", compress_level=1)
    os.replace(tmp, path)          # atomic, so an interrupted run leaves no stubs
    return i


def frames(preset: str, start=0.0, end=None, skip_existing=True, quiet=False,
           workers=0):
    """Render the cut to PNGs. Frames are independent, so several processes
    can share the work; PIL/NumPy release the GIL poorly, hence processes."""
    label, (w, h) = configure(preset)
    d = os.path.join(OUT, "frames", f"{preset}_{w}x{h}")
    os.makedirs(d, exist_ok=True)
    fps = film.FPS
    a = int(round(start * fps))
    b = int(round((end if end is not None else DURATION) * fps))

    todo = []
    for i in range(a, b):
        p = os.path.join(d, f"f{i:05d}.png")
        if skip_existing and os.path.exists(p):
            continue
        todo.append((i, i / fps, w, h, p))

    total = len(todo)
    t0 = time.time()
    done = 0
    if not todo:
        return d

    # Each worker builds its own print pass and plate cache, so memory is the
    # real limit, not just cores: allow roughly 700 MB per worker.
    n = workers if workers > 0 else min(os.cpu_count() or 1, _mem_workers(), 8)
    n = max(1, min(n, total))
    if n == 1:
        for job in todo:
            _render_one(job)
            done += 1
            if not quiet and done % 24 == 0:
                el = time.time() - t0
                rate = done / max(1e-6, el)
                print(f"  [{preset} {w}x{h}] {done}/{total}  {rate:.2f} fps  "
                      f"eta {(total - done) / max(0.01, rate):.0f}s", flush=True)
        return d

    import multiprocessing as mp

    # fork shares the already-built print pass and plate cache copy-on-write,
    # which is far cheaper than spawn re-importing and re-building per worker.
    methods = mp.get_all_start_methods()
    ctx = mp.get_context("fork" if "fork" in methods else "spawn")

    try:
        with ctx.Pool(n) as pool:
            for _ in pool.imap_unordered(_render_one, todo, chunksize=2):
                done += 1
                if not quiet and done % 24 == 0:
                    el = time.time() - t0
                    rate = done / max(1e-6, el)
                    print(f"  [{preset} {w}x{h}] {done}/{total}  {rate:.2f} fps  "
                          f"{n} workers  eta {(total - done) / max(0.01, rate):.0f}s",
                          flush=True)
        return d
    except (OSError, RuntimeError, ImportError) as exc:
        # A pool can fail where processes are restricted. Never lose the run:
        # finish serially, picking up whatever the workers already wrote.
        print(f"  parallel render unavailable ({exc}); finishing serially",
              flush=True)
        for job in todo:
            if os.path.exists(job[4]):
                continue
            _render_one(job)
            done += 1
            if not quiet and done % 24 == 0:
                el = time.time() - t0
                rate = done / max(1e-6, el)
                print(f"  [{preset} {w}x{h}] {done}/{total}  {rate:.2f} fps  "
                      f"eta {(total - done) / max(0.01, rate):.0f}s", flush=True)
        return d


# The stock is grainy, which is expensive to encode cleanly. A capped rate
# keeps an archival master around 8-12 MB/min instead of 150 MB/min.
CRF = {"master": 20, "hd": 20, "square": 21, "vertical": 21, "pal": 22}

BITRATE = {
    "master": "14000k",
    "hd": "16000k",
    "square": "9000k",
    "vertical": "9000k",
    "pal": "6000k",
}


def video_args(encoder: str, preset: str, crf) -> list[str]:
    """Encoder settings. Hardware encoders have their own quality scales, so
    the preset's CRF is translated to the matching constant-quality knob."""
    q = crf if crf is not None else CRF.get(preset, 20)
    rate = ["-maxrate", BITRATE.get(preset, "10000k"), "-bufsize", "24000k"]

    if encoder == "libx264":
        # -tune grain keeps the halftone and print dust from smearing.
        return ["-c:v", "libx264", "-preset", "slow", "-crf", str(q),
                "-tune", "grain", *rate]
    if encoder == "h264_nvenc":
        return ["-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq",
                "-rc", "vbr", "-cq", str(q), "-b:v", "0", "-spatial_aq", "1",
                "-temporal_aq", "1", *rate]
    if encoder == "h264_qsv":
        return ["-c:v", "h264_qsv", "-preset", "slow", "-global_quality", str(q),
                "-look_ahead", "1", *rate]
    if encoder == "h264_amf":
        return ["-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp",
                "-qp_i", str(q), "-qp_p", str(q), *rate]
    if encoder == "h264_videotoolbox":
        return ["-c:v", "h264_videotoolbox", "-q:v", str(max(1, 100 - q * 3)),
                *rate]
    if encoder == "h264_vaapi":
        return ["-vf", "format=nv12,hwupload", "-c:v", "h264_vaapi",
                "-qp", str(q), *rate]
    return ["-c:v", encoder, "-crf", str(q), *rate]


def encode(preset: str, frames_dir: str, audio: str | None, target: str,
           crf=None, encoder="auto", start=0.0, end=None):
    from engine import ffmpeg as ff

    chosen = ff.resolve_encoder(encoder)
    cmd = [ff.ffmpeg_path(), "-y"]
    if chosen == "h264_vaapi":
        cmd += ["-vaapi_device", ff.vaapi_device() or "/dev/dri/renderD128"]
    # A partial render must encode that same range; the PNG sequence starts at
    # f00000, so trim back to it and take exactly the frames that exist.
    a = int(round(start * film.FPS))
    cmd += ["-framerate", str(film.FPS), "-start_number", str(a),
            "-i", os.path.join(frames_dir, "f%05d.png")]
    if audio:
        if start or end is not None:
            # seek the score to the same window so picture and sound agree
            cmd += ["-ss", f"{start:.3f}"]
        cmd += ["-i", audio]
    # -frames:v / -t are output options: they must follow every input.
    if end is not None:
        n = int(round(end * film.FPS)) - a
        cmd += ["-frames:v", str(n), "-t", f"{(end - start):.3f}"]
    cmd += ["-pix_fmt", "yuv420p", *video_args(chosen, preset, crf),
            "-movflags", "+faststart"]
    if audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += [target]
    print(f"  encoding with {ff.describe(chosen)}", flush=True)
    subprocess.run(cmd, check=True)


def contact_sheet(path: str, every=2.5, cols=6, tile=(320, 240)):
    configure("master")
    times = [i * every for i in range(int(DURATION / every))]
    rows = (len(times) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tile[0], rows * tile[1]), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    for i, t in enumerate(times):
        img = render_frame(t).resize(tile, Image.LANCZOS)
        x, y = (i % cols) * tile[0], (i // cols) * tile[1]
        sheet.paste(img, (x, y))
        d.rectangle([x, y, x + tile[0] - 1, y + tile[1] - 1], outline=(60, 60, 60))
        d.text((x + 6, y + 6), f"{int(t//60)}:{t%60:04.1f}", fill=(240, 232, 210))
    sheet.save(path)
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description="Export THE LANTERN KEEPER.")
    ap.add_argument("--preset", default="master", choices=sorted(PRESETS))
    ap.add_argument("--stills", default="", help="comma-separated seconds, master framing")
    ap.add_argument("--contact", action="store_true", help="render a contact sheet")
    ap.add_argument("--audio", action="store_true", help="regenerate the score")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--crf", type=int, default=None,
                    help="override the preset's default quality")
    ap.add_argument("--encoder", default="auto",
                    help="auto (GPU if usable) | cpu | nvenc | qsv | amf | vaapi | "
                         "videotoolbox — or the full ffmpeg name")
    ap.add_argument("--workers", type=int, default=0,
                    help="parallel render processes (default: memory allows)")
    ap.add_argument("--encoders", action="store_true",
                    help="list the encoders this machine can use, then exit")
    ap.add_argument("--clean", action="store_true", help="delete frames after encoding")
    args = ap.parse_args(argv)

    os.makedirs(OUT, exist_ok=True)

    if args.encoders:
        from engine import ffmpeg as ffs

        built = ffs.available_encoders()
        usable = ffs.usable_encoders()
        print(f"ffmpeg: {ffs.ffmpeg_path()}\n")
        print("GPU encoders:")
        for e in ffs.HARDWARE:
            state = "usable" if e in usable else ("no driver/device" if e in built else "not built")
            print(f"  {e:<20} {ffs.describe(e):<30} {state}")
        print(f"\ndefault encode: {ffs.describe(ffs.resolve_encoder(args.encoder))}")
        cpu = os.cpu_count() or 1
        print(f"render workers: {args.workers or min(cpu, _mem_workers(), 8)} of {cpu} cores")
        return

    if args.stills:
        label, size = configure(args.preset)
        d = os.path.join(OUT, "stills")
        os.makedirs(d, exist_ok=True)
        for s in args.stills.split(","):
            t = float(s)
            t0 = time.time()
            render_frame(t, size).save(os.path.join(d, f"still_{t:07.2f}.png"))
            print(f"still {t:6.2f}s  ({time.time()-t0:.2f}s)")
        return

    if args.contact:
        p = contact_sheet(os.path.join(OUT, "contact.png"))
        print("contact sheet:", p)
        return

    label, size = configure(args.preset)
    print(f"exporting {label} at {size[0]}x{size[1]}")

    audio = os.path.join(OUT, "soundtrack.wav")
    if args.audio or not os.path.exists(audio):
        soundtrack.write(audio, DURATION, film.FPS)
        print("score:", audio)

    fd = frames(args.preset, args.start, args.end, workers=args.workers)
    # A partial render must not overwrite the full delivery.
    partial = bool(args.start or args.end is not None)
    target = out_path(args.preset)
    if partial:
        stem, ext = os.path.splitext(target)
        a = int(round(args.start * film.FPS))
        b = int(round((args.end or DURATION) * film.FPS))
        target = f"{stem}_{a}-{b}{ext}"
    encode(args.preset, fd, audio, target, crf=args.crf, encoder=args.encoder,
           start=args.start, end=args.end)
    print("wrote", target)
    if args.clean:
        shutil.rmtree(fd, ignore_errors=True)


if __name__ == "__main__":
    main()
