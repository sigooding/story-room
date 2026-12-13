"""Make a web-friendly copy of the master for the preview page."""

from __future__ import annotations

import os
import subprocess

from engine import ffmpeg as ffs

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")


def web_copy(src: str | None = None, dst: str | None = None, crf=23,
             maxrate="4500k", encoder="auto"):
    """Same picture and sound, lighter file — for streaming, not archiving.

    This is a plain transcode, so if the machine has a hardware encoder the
    GPU does the work and the whole copy takes seconds.
    """
    src = src or os.path.join(OUT, "the_lantern_keeper_master.mp4")
    dst = dst or os.path.join(OUT, "the_lantern_keeper_web.mp4")
    if not os.path.exists(src):
        raise SystemExit(f"no master to copy: {src}")

    chosen = ffs.resolve_encoder(encoder)
    rate = ["-maxrate", maxrate, "-bufsize", "9000k"]
    if chosen == "libx264":
        video = ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), *rate]
    elif chosen == "h264_nvenc":
        video = ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr",
                 "-cq", str(crf), "-b:v", "0", *rate]
    elif chosen == "h264_qsv":
        video = ["-c:v", "h264_qsv", "-preset", "medium",
                 "-global_quality", str(crf), *rate]
    elif chosen == "h264_amf":
        video = ["-c:v", "h264_amf", "-quality", "quality", "-rc", "cqp",
                 "-qp_i", str(crf), "-qp_p", str(crf), *rate]
    elif chosen == "h264_videotoolbox":
        video = ["-c:v", "h264_videotoolbox", "-q:v", str(max(1, 100 - crf * 3)),
                 *rate]
    else:  # h264_vaapi
        video = ["-vf", "format=nv12,hwupload", "-c:v", "h264_vaapi",
                 "-qp", str(crf), *rate]

    cmd = [ffs.ffmpeg_path(), "-y"]
    if chosen == "h264_vaapi":
        cmd += ["-vaapi_device", ffs.vaapi_device() or "/dev/dri/renderD128"]
    cmd += ["-i", src, *video, "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart", dst]
    print("web copy with", ffs.describe(chosen))
    subprocess.run(cmd, check=True)
    return dst


if __name__ == "__main__":
    print(web_copy())
