"""Make a web-friendly copy of the master for the preview page."""

from __future__ import annotations

import os
import subprocess

from engine.ffmpeg import ffmpeg_path

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")


def web_copy(src: str | None = None, dst: str | None = None, crf=23, maxrate="4500k"):
    """Same picture and sound, lighter file — for streaming, not archiving."""
    src = src or os.path.join(OUT, "the_lantern_keeper_master.mp4")
    dst = dst or os.path.join(OUT, "the_lantern_keeper_web.mp4")
    if not os.path.exists(src):
        raise SystemExit(f"no master to copy: {src}")
    subprocess.run(
        [
            ffmpeg_path(), "-y", "-i", src,
            "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
            "-maxrate", maxrate, "-bufsize", "9000k",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart",
            dst,
        ],
        check=True,
    )
    return dst


if __name__ == "__main__":
    print(web_copy())
