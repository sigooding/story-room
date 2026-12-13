"""Locate ffmpeg and work out which video encoders this machine can use.

The renderer itself is CPU work (Pillow + NumPy), but the encode can run on a
GPU. Rather than guess from the operating system, we probe: ask the bundled
ffmpeg what it was built with, then try a two-frame test encode so a driver
that is missing the required device still falls back cleanly to libx264.
"""

from __future__ import annotations

import functools
import glob
import os
import subprocess

# Hardware encoders, best-first. `device` is the switch ffmpeg needs for the
# VAAPI family; the others find their device by themselves.
HARDWARE = ("h264_nvenc", "h264_qsv", "h264_amf", "h264_vaapi", "h264_videotoolbox")

VAAPI_DEVICES = ("/dev/dri/renderD128", "/dev/dri/renderD129")


def ffmpeg_path() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


@functools.lru_cache(maxsize=1)
def available_encoders() -> frozenset[str]:
    """Encoder names this ffmpeg build knows about, e.g. {'libx264', ...}."""
    try:
        out = subprocess.run(
            [ffmpeg_path(), "-hide_banner", "-encoders"],
            capture_output=True,
            text=True,
            timeout=30,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return frozenset({"libx264"})
    names = set()
    for line in out.splitlines():
        parts = line.split()
        # " V....D h264_nvenc           NVIDIA NVENC H.264 encoder"
        if len(parts) >= 2 and parts[0].startswith("V") and parts[1] != "=":
            names.add(parts[1])
    names.add("libx264")
    return frozenset(names)


def vaapi_device() -> str | None:
    for dev in VAAPI_DEVICES:
        if os.path.exists(dev):
            return dev
    for dev in sorted(glob.glob("/dev/dri/renderD*")):
        return dev
    return None


def _probe(encoder: str) -> bool:
    """A real one-frame encode: catches missing drivers, not just builds."""
    cmd = [ffmpeg_path(), "-hide_banner", "-loglevel", "error",
           "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.05"]
    if encoder == "h264_vaapi":
        dev = vaapi_device()
        if not dev:
            return False
        cmd += ["-vaapi_device", dev, "-vf", "format=nv12,hwupload"]
        cmd += ["-c:v", encoder, "-qp", "26"]
    else:
        cmd += ["-c:v", encoder, "-frames:v", "1"]
    cmd += ["-f", "null", "-"]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=25)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0


@functools.lru_cache(maxsize=1)
def usable_encoders() -> tuple[str, ...]:
    """Hardware encoders that actually work here, best first."""
    built = available_encoders()
    return tuple(e for e in HARDWARE if e in built and _probe(e))


def resolve_encoder(requested: str = "auto") -> str:
    """`auto` → the best working hardware encoder, else libx264.

    The environment variable STORY_ROOM_ENCODER overrides the command line so
    a render farm can pin a codec without editing scripts.
    """
    requested = (os.environ.get("STORY_ROOM_ENCODER") or requested or "auto").lower()
    # short names people actually type
    requested = {"gpu": "auto", "x264": "libx264", "nvenc": "h264_nvenc",
                 "qsv": "h264_qsv", "amf": "h264_amf", "vaapi": "h264_vaapi",
                 "videotoolbox": "h264_videotoolbox", "vt": "h264_videotoolbox",
                 }.get(requested, requested)
    if requested in ("auto", ""):
        usable = usable_encoders()
        return usable[0] if usable else "libx264"
    if requested in ("cpu", "x264", "libx264"):
        return "libx264"
    if requested not in available_encoders():
        have = [e for e in HARDWARE if e in available_encoders()]
        raise SystemExit(
            f"this ffmpeg has no {requested!r} encoder. Available GPU encoders: "
            + (", ".join(have) if have else "none")
            + ". Use --encoder auto or cpu."
        )
    if requested in HARDWARE and not _probe(requested):
        raise SystemExit(
            f"{requested} is compiled in but failed a test encode — check the "
            "driver, or use --encoder auto / cpu"
        )
    return requested


def describe(encoder: str) -> str:
    return {
        "libx264": "libx264 (CPU)",
        "h264_nvenc": "NVIDIA NVENC (GPU)",
        "h264_qsv": "Intel Quick Sync (GPU)",
        "h264_amf": "AMD AMF (GPU)",
        "h264_vaapi": "VAAPI (GPU)",
        "h264_videotoolbox": "Apple VideoToolbox (GPU)",
    }.get(encoder, encoder)
