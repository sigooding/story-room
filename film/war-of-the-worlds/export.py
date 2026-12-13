"""THE WAR OF THE WORLDS — render and encode.

    python export.py                     # master + web copy + soundtrack
    python export.py --stills 12,48,96   # a few check frames
    python export.py --contact           # a contact sheet
    python export.py --frames-only       # frames, no encode
    python export.py --workers 2

Frames are cached under out/frames/<preset>/ and writes are atomic, so an
interrupted render resumes where it stopped.
"""

from __future__ import annotations

import argparse
import math
import os
import shutil
import subprocess
import sys
import time
from multiprocessing import Pool

import numpy as np
from PIL import Image

import imageio_ffmpeg
import wotwfilm
from plstyle import FPS
from shots import DURATION, SHOTS, TITLE_DUR, timeline

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# The picture is 4:3 and every dimension stays even for yuv420p.
PRESETS = {
    # the cut that was actually delivered: 1152x864 at crf 26 is ~2 MB/s and is
    # the size/quality line for this film; 1376x1032 with grain came out at 215 MB
    "master": dict(w=1152, h=864, crf="26", render=(1152, 864),
                   extra=["-maxrate", "9M", "-bufsize", "18M"]),
    "web": dict(w=918, h=688, crf="27", render=(918, 688),
                extra=["-maxrate", "6M", "-bufsize", "12M"]),
}


def configure(preset: str) -> tuple[int, int]:
    return PRESETS[preset]["render"]


def _render_one(job):
    idx, t, w, h, path = job
    if os.path.exists(path):
        return idx
    import wotwfilm as F

    frame = F.render_frame(t, size=(w, h))
    tmp = path + ".tmp.png"
    frame.save(tmp, compress_level=1)
    os.replace(tmp, path)
    return idx


def render_frames(preset: str, workers: int = 0, quiet: bool = False,
                  start: float = 0.0, end: float | None = None) -> str:
    w, h = configure(preset)
    d = os.path.join(OUT, "frames", preset)
    os.makedirs(d, exist_ok=True)
    total = int(round(DURATION * FPS))
    i0 = int(math.floor(start * FPS))
    i1 = total if end is None else min(total, int(math.ceil(end * FPS)))
    jobs = [(i, i / FPS, w, h, os.path.join(d, f"{i:05d}.png")) for i in range(i0, i1)]
    pending = [j for j in jobs if not os.path.exists(j[4])]
    if not pending:
        return d

    workers = workers or max(1, min(2, (os.cpu_count() or 2)))
    if not quiet:
        print(f"rendering {len(pending)} frames at {w}x{h} on {workers} worker(s)")
    t0 = time.time()
    done = 0
    if workers == 1:
        for j in pending:
            _render_one(j)
            done += 1
            if not quiet and done % 25 == 0:
                el = time.time() - t0
                print(f"  {done}/{len(pending)}  {el / done:.2f}s/frame  "
                      f"eta {(len(pending) - done) * el / done / 60:.1f} min", flush=True)
    else:
        with Pool(workers) as pool:
            for _ in pool.imap_unordered(_render_one, pending, chunksize=2):
                done += 1
                if not quiet and done % 50 == 0:
                    el = time.time() - t0
                    print(f"  {done}/{len(pending)}  {el / done:.2f}s/frame  "
                          f"eta {(len(pending) - done) * el / done / 60:.1f} min", flush=True)
    return d


def encode(frames_dir: str, preset: str, audio: str | None, target: str,
           start_number: int = 0) -> str:
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = PRESETS[preset]
    # downscale the 2x frames with a soft kernel so the line art stays like film
    rw, rh = p["render"]
    if (rw, rh) == (p["w"], p["h"]):
        dscale = "eq=contrast=1.02:saturation=1.03:gamma=0.99"
    else:
        dscale = (f"scale={p['w']}:{p['h']}:flags=lanczos,"
                  "eq=contrast=1.02:saturation=1.03:gamma=0.99")
    cmd = [
        ff, "-y", "-hide_banner", "-loglevel", "error",
        "-framerate", str(FPS), "-start_number", str(start_number),
        "-i", os.path.join(frames_dir, "%05d.png"),
    ]
    if audio:
        cmd += ["-i", audio]
    cmd += [
        "-vf", dscale,
        "-c:v", "libx264", "-preset", "slow", "-crf", p["crf"],
        *p.get("extra", []),
        "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
        "-movflags", "+faststart",
    ]
    if audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += [target]
    subprocess.run(cmd, check=True)
    return target


def stills(times, w=None, h=None, tag="still"):
    os.makedirs(OUT, exist_ok=True)
    w, h = (w, h) if w and h else PRESETS["master"]["render"]
    paths = []
    for t in times:
        out = os.path.join(OUT, f"{tag}_{float(t):06.1f}.jpg")
        wotwfilm.render_frame(float(t), size=(w, h)).save(out, quality=93)
        paths.append(out)
    return paths


def contact_sheet(path: str, every: float = 3.0, cols: int = 6, tile=(300, 226)):
    os.makedirs(OUT, exist_ok=True)
    times = [i * every for i in range(int(DURATION / every) + 1)]
    thumbs = []
    for t in times:
        im = wotwfilm.render_frame(t, size=PRESETS["master"]["render"])
        thumbs.append(im.resize(tile, Image.LANCZOS))
    rows = math.ceil(len(thumbs) / cols)
    sheet = Image.new("RGB", (cols * tile[0], rows * tile[1]), (10, 10, 10))
    for i, th in enumerate(thumbs):
        sheet.paste(th, ((i % cols) * tile[0], (i // cols) * tile[1]))
    sheet.save(path)
    return path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset", default="master", choices=list(PRESETS))
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--stills", default=None)
    ap.add_argument("--contact", action="store_true")
    ap.add_argument("--frames-only", action="store_true")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--audio", default=os.path.join(OUT, "soundtrack.wav"))
    args = ap.parse_args(argv)

    if args.stills:
        times = [float(x) for x in args.stills.split(",")]
        for p in stills(times):
            print(p)
        return

    if args.contact:
        print(contact_sheet(os.path.join(OUT, "contact.jpg")))
        return

    frames_dir = render_frames(args.preset, args.workers, start=args.start, end=args.end)
    if args.frames_only:
        print(frames_dir)
        return
    if not os.path.exists(args.audio):
        print("! no soundtrack yet — run: python make_audio.py", file=sys.stderr)
    target = os.path.join(OUT, "war_of_the_worlds_master.mp4" if args.preset == "master"
                          else f"war_of_the_worlds_{args.preset}.mp4")
    print(encode(frames_dir, args.preset, args.audio if os.path.exists(args.audio) else None, target))


if __name__ == "__main__":
    main()
