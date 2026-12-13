"""NUMBER FOUR WITH A BULLET — render and encode.

    python export_sh.py                     # master + web copy
    python export_sh.py --stills 4,30,55    # a few check frames
    python export_sh.py --contact           # a contact sheet
    python export_sh.py --frames-only
    python export_sh.py --workers 4

Frames are cached under out/frames/<preset>/ and every write is atomic, so
an interrupted render resumes where it stopped rather than starting again.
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

from PIL import Image

import shfilm
from cornstyle import FPS
from shots_sh import total_duration

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
RELEASE = os.path.join(HERE, "release")
DURATION = total_duration()

# 4:3, every dimension even for yuv420p.
PRESETS = {
    "master": dict(w=1152, h=864, crf="25", render=(1152, 864),
                   extra=["-maxrate", "10M", "-bufsize", "20M"]),
    "web": dict(w=912, h=684, crf="27", render=(912, 684),
                extra=["-maxrate", "6M", "-bufsize", "12M"]),
}


def ffmpeg_exe() -> str:
    """The shared engine first, then imageio's copy, then whatever is on PATH."""
    try:
        sys.path.insert(0, os.path.dirname(HERE))
        from engine.ffmpeg import ffmpeg_path
        return ffmpeg_path()
    except Exception:
        pass
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    exe = shutil.which("ffmpeg")
    if not exe:
        raise RuntimeError("no ffmpeg: pip install imageio-ffmpeg, or apt install ffmpeg")
    return exe


def configure(preset: str):
    return PRESETS[preset]["render"]


def _render_one(job):
    idx, t, w, h, path = job
    if os.path.exists(path):
        return idx
    import shfilm as F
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

    workers = workers or max(1, min(4, (os.cpu_count() or 2)))
    if not quiet:
        print(f"rendering {len(pending)} of {len(jobs)} frames at {w}x{h} "
              f"on {workers} worker(s)", flush=True)
    t0 = time.time()
    done = 0
    if workers == 1:
        for j in pending:
            _render_one(j)
            done += 1
            if not quiet and done % 25 == 0:
                el = time.time() - t0
                print(f"  {done}/{len(pending)}  {el/done:.2f}s/frame  "
                      f"eta {(len(pending)-done)*el/done/60:.1f} min", flush=True)
    else:
        with Pool(workers) as pool:
            for _ in pool.imap_unordered(_render_one, pending, chunksize=2):
                done += 1
                if not quiet and done % 50 == 0:
                    el = time.time() - t0
                    print(f"  {done}/{len(pending)}  {el/done:.2f}s/frame  "
                          f"eta {(len(pending)-done)*el/done/60:.1f} min", flush=True)
    if not quiet:
        print(f"  {done} frames in {(time.time()-t0)/60:.1f} min", flush=True)
    return d


def encode(frames_dir: str, preset: str, audio: str | None, target: str,
           start_number: int = 0) -> str:
    ff = ffmpeg_exe()
    p = PRESETS[preset]
    rw, rh = p["render"]
    grade = "eq=contrast=1.03:saturation=1.05:gamma=0.99"
    vf = grade if (rw, rh) == (p["w"], p["h"]) else \
        f"scale={p['w']}:{p['h']}:flags=lanczos,{grade}"
    cmd = [ff, "-y", "-hide_banner", "-loglevel", "error",
           "-framerate", str(FPS), "-start_number", str(start_number),
           "-i", os.path.join(frames_dir, "%05d.png")]
    if audio:
        cmd += ["-i", audio]
    cmd += ["-vf", vf,
            "-c:v", "libx264", "-preset", "slow", "-crf", p["crf"],
            *p.get("extra", []),
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
            "-movflags", "+faststart"]
    if audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += [target]
    os.makedirs(os.path.dirname(target), exist_ok=True)
    subprocess.run(cmd, check=True)
    return target


def stills(times, w=None, h=None, tag="still", outdir=None):
    outdir = outdir or OUT
    os.makedirs(outdir, exist_ok=True)
    w, h = (w, h) if w and h else PRESETS["master"]["render"]
    paths = []
    for t in times:
        out = os.path.join(outdir, f"{tag}_{float(t):06.1f}.jpg")
        shfilm.render_frame(float(t), size=(w, h)).save(out, quality=93)
        paths.append(out)
    return paths


def contact_sheet(path: str, every: float = 3.5, cols: int = 7, tile=(300, 225)):
    os.makedirs(os.path.dirname(path) or OUT, exist_ok=True)
    times = [i * every for i in range(int(DURATION / every) + 1)]
    thumbs = [shfilm.render_frame(t, size=PRESETS["master"]["render"]).resize(tile, Image.LANCZOS)
              for t in times]
    rows = math.ceil(len(thumbs) / cols)
    sheet = Image.new("RGB", (cols * tile[0], rows * tile[1]), (10, 10, 14))
    for i, th in enumerate(thumbs):
        sheet.paste(th, ((i % cols) * tile[0], (i // cols) * tile[1]))
    sheet.save(path, quality=92)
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
        for p in stills([float(x) for x in args.stills.split(",")]):
            print(p)
        return
    if args.contact:
        print(contact_sheet(os.path.join(OUT, "contact.jpg")))
        return

    frames_dir = render_frames(args.preset, args.workers, start=args.start, end=args.end)
    if args.frames_only:
        print(frames_dir)
        return
    audio = args.audio if os.path.exists(args.audio) else None
    if audio is None:
        print("! no soundtrack yet — run: python make_audio_sh.py", file=sys.stderr)
    name = "number_four_with_a_bullet"
    target = os.path.join(RELEASE, f"{name}_master.mp4" if args.preset == "master"
                          else f"{name}_{args.preset}.mp4")
    print(encode(frames_dir, args.preset, audio, target))


if __name__ == "__main__":
    main()
