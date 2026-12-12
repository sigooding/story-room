"""Locate the ffmpeg binary that ships with imageio-ffmpeg."""

from __future__ import annotations


def ffmpeg_path() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()
