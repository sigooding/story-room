"""A tiny, deterministic 1970s screen-print film studio.

Every frame is drawn with Pillow, then pushed through a print/telecine
pipeline (misregistered ink passes, halftone dots, film grain, gate weave,
vignette, gate hair, dust). No external binaries beyond ffmpeg are needed.
"""

from .studio import Studio, PALETTES, ease, ease_in, ease_out, ease_in_out, spring
from .engrave import engrave

__all__ = [
    "Studio",
    "PALETTES",
    "ease",
    "ease_in",
    "ease_out",
    "ease_in_out",
    "spring",
    "engrave",
]
