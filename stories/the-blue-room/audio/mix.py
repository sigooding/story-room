#!/usr/bin/env python3
"""
THE BLUE ROOM — score, tape hiss, motor-court drone, and the two voices.

No samples and no loops: everything under the words is synthesised here.
The voice takes in raw/ are the only recorded audio.

  figg_*.mp3   voice-02, the investigator: dry, close, a small plaster room
  vera_01.mp3  voice-03, the dead woman's statement: a cassette left in a
               drawer — band-limited, warped, and a little distant

Output:
  out/score.wav           instrumental bed, 3:10
  out/the_blue_room.mp3   bed + the five takes, mixed
  out/vera_statement.mp3  the statement alone, for the page

Run:  python3 mix.py      (needs numpy; ffmpeg comes from imageio-ffmpeg,
      or set FFMPEG=/path/to/ffmpeg)
"""

from __future__ import annotations

import math
import os
import shutil
import subprocess
import sys
import wave

import numpy as np

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
OUT = os.path.join(HERE, "out")
TOTAL = 205.0  # seconds

TAKES = [
    ("figg_01.mp3", "figg", 6.0, 1.00),    # the form, and the room
    ("vera_01.mp3", "vera", 40.0, 0.60),   # her statement, on tape
    ("figg_02.mp3", "figg", 73.0, 1.00),   # exhibit A, the hands
    ("figg_03.mp3", "figg", 103.0, 1.00),  # exhibit B, the coat
    ("figg_04.mp3", "figg", 129.0, 0.96),  # the recommendation
    ("figg_05.mp3", "figg", 154.0, 0.94),  # why a woman does it
    ("figg_06.mp3", "figg", 178.0, 0.98),  # still wrong
]


# ---------------------------------------------------------------- utilities

def ffmpeg() -> str:
    env = os.environ.get("FFMPEG")
    if env and os.path.exists(env):
        return env
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise SystemExit("ffmpeg not found: pip install imageio-ffmpeg or set FFMPEG")


def write_wav(path: str, x: np.ndarray) -> None:
    x = np.clip(x, -1.0, 1.0)
    pcm = (x * 32767.0).astype("<i2")
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
        pcm = (np.clip(x, -1, 1) * 32767.0).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.reshape(-1).tobytes())


def t(n: int) -> np.ndarray:
    return np.arange(n, dtype=np.float64) / SR


def rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def smooth(x: np.ndarray, width: int) -> np.ndarray:
    if width <= 1:
        return x
    k = np.ones(width, dtype=np.float64) / width
    return np.convolve(x, k, mode="same")


def fft_band(x: np.ndarray, lo: float | None, hi: float | None) -> np.ndarray:
    """Band-limit in the frequency domain. Clean and fast for short buffers."""
    n = x.size
    spec = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    mask = np.ones_like(freqs)
    if lo:
        mask = mask / (1.0 + np.exp(-(freqs - lo) / 30.0))
    if hi:
        mask = mask / (1.0 + np.exp((freqs - hi) / 120.0))
    return np.fft.irfft(spec * mask, n=n)


def normalise(x: np.ndarray, peak: float = 0.9) -> np.ndarray:
    m = float(np.max(np.abs(x))) or 1.0
    return x * (peak / m)


# ---------------------------------------------------------------- score parts

def pad(dur: float, freqs, seed: int, gain: float = 0.20) -> np.ndarray:
    """Slow, detuned, breathing string-ish pad: three detuned voices per
    note, independent vibrato, a forty-second swell."""
    n = int(dur * SR)
    tt = t(n)
    out = np.zeros(n)
    r = rng(seed)
    for f in freqs:
        for det in (-0.6, 0.0, 0.75):
            vib_rate = 0.07 + 0.05 * r.random()
            vib_depth = 0.0025 + 0.002 * r.random()
            phase = (2 * np.pi * (f + det) * tt
                     + vib_depth * np.sin(2 * np.pi * vib_rate * tt + r.random() * 6.28))
            out += np.sin(phase) + 0.22 * np.sin(2 * phase) + 0.07 * np.sin(3 * phase)
    out /= (len(freqs) * 3)
    swell = 0.55 + 0.45 * np.sin(2 * np.pi * tt / 41.0 - 1.2)
    fade = np.minimum(1.0, tt / 8.0) * np.minimum(1.0, (dur - tt) / 12.0)
    return out * swell * fade * gain


def drone(dur: float, root: float = 55.0, gain: float = 0.05) -> np.ndarray:
    """The motor court at night: mains hum two floors down, and a slow
    beating harmonic that makes the room feel wired."""
    n = int(dur * SR)
    tt = t(n)
    out = (0.60 * np.sin(2 * np.pi * root * tt)
           + 0.28 * np.sin(2 * np.pi * root * 2.0 * tt + 0.4)
           + 0.16 * np.sin(2 * np.pi * 59.4 * tt)
           + 0.09 * np.sin(2 * np.pi * 119.1 * tt))
    breathe = 0.7 + 0.3 * np.sin(2 * np.pi * tt / 57.0)
    fade = np.minimum(1.0, tt / 10.0) * np.minimum(1.0, (dur - tt) / 16.0)
    return out * breathe * fade * gain


def tape_hiss(dur: float, gain: float = 0.014, seed: int = 7) -> np.ndarray:
    n = int(dur * SR)
    tt = t(n)
    white = rng(seed).normal(0, 1, n)
    shaped = fft_band(white, 900, 9000)
    wobble = 1.0 + 0.16 * np.sin(2 * np.pi * tt * 0.31) + 0.07 * np.sin(2 * np.pi * tt * 1.13)
    fade = np.minimum(1.0, tt / 6.0) * np.minimum(1.0, (dur - tt) / 10.0)
    return shaped * wobble * fade * gain


def rain_on_glass(dur: float, gain: float = 0.02, seed: int = 11) -> np.ndarray:
    """Sparse, filtered transients: the highway outside the caff at 11:40."""
    n = int(dur * SR)
    r = rng(seed)
    out = np.zeros(n)
    for c in r.integers(0, n - int(0.05 * SR), size=int(dur * 22)):
        length = int(0.02 * SR)
        env = np.exp(-np.linspace(0, 9, length))
        out[c:c + length] += r.normal(0, 1, length) * env * (0.2 + 0.8 * r.random())
    out = fft_band(out, 1500, 7000)
    fade = np.minimum(1.0, t(n) / 6.0) * np.minimum(1.0, (dur - t(n)) / 10.0)
    return out * fade * gain


def reel_click(dur: float, gain: float = 0.035, seed: int = 13) -> np.ndarray:
    """A few 16mm gate clicks at the chapter breaks. Not a metronome."""
    n = int(dur * SR)
    out = np.zeros(n)
    r = rng(seed)
    for at in (18.0, 61.0, 96.0, 128.0, 163.0, 192.0):
        i = int(at * SR)
        length = int(0.05 * SR)
        if i + length >= n:
            continue
        env = np.exp(-np.linspace(0, 14, length))
        out[i:i + length] += r.normal(0, 1, length) * env
    return fft_band(out, 300, 4500) * gain


def build_score() -> np.ndarray:
    n = int(TOTAL * SR)
    tt = t(n)
    mix = (pad(TOTAL, [73.42, 110.0, 146.83, 174.61], seed=1, gain=0.20)          # Dm
           + pad(TOTAL, [77.78, 116.54, 155.56, 185.00], seed=2, gain=0.13)
           * (0.5 + 0.5 * np.tanh((tt - 86.0) / 18.0))
           + pad(TOTAL, [69.30, 103.83, 138.59, 164.81], seed=3, gain=0.11)        # the hinge
           * (0.5 + 0.5 * np.tanh((tt - 142.0) / 16.0)))
    mix += drone(TOTAL, 55.0, gain=0.055)
    mix += tape_hiss(TOTAL)
    mix += rain_on_glass(TOTAL)
    mix += reel_click(TOTAL)
    mix += smooth(rng(99).normal(0, 1, n), 32) * 0.008  # room-tone floor
    env = np.ones(n)
    env[:int(9 * SR)] *= np.linspace(0.2, 1.0, int(9 * SR))
    env[int(185 * SR):] *= np.linspace(1.0, 0.0, n - int(185 * SR))
    return normalise(mix * env, 0.60)


# ---------------------------------------------------------------- voice chain

def decode_chain(path: str, kind: str) -> np.ndarray:
    """Decode the take and put it through the appropriate 1974 chain."""
    ff = ffmpeg()
    tmp = os.path.join(OUT, "_tmp.wav")
    if kind == "figg":
        filters = [
            "asetrate=44100*0.985", "aresample=44100",
            "highpass=f=85", "lowpass=f=7200",
            "acompressor=threshold=-18dB:ratio=3:attack=8:release=180:makeup=2",
            "aecho=0.84:0.42:17|29:0.10|0.055",
            "alimiter=limit=0.92",
        ]
    else:
        filters = [
            "asetrate=44100*0.952", "aresample=44100",
            "highpass=f=330", "lowpass=f=3300",
            "acompressor=threshold=-22dB:ratio=4:attack=12:release=220:makeup=4",
            "aecho=0.80:0.50:44|71:0.16|0.09",
            "alimiter=limit=0.90",
        ]
    subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error",
                    "-i", path, "-af", ",".join(filters),
                    "-ar", str(SR), "-ac", "1", tmp], check=True)
    with wave.open(tmp) as w:
        raw = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768.0
    os.remove(tmp)

    # a whisper of tape wobble, done properly in numpy
    n = raw.size
    tt = t(n)
    drift = (1.0 + 0.0016 * np.sin(2 * np.pi * 0.47 * tt)
             + 0.0009 * np.sin(2 * np.pi * 2.9 * tt))
    idx = np.clip(np.cumsum(drift), 0, n - 1)
    return np.interp(np.arange(n), idx, raw)


# ---------------------------------------------------------------- mix

def main() -> None:
    os.makedirs(OUT, exist_ok=True)

    print("score …")
    score = build_score()
    write_wav(os.path.join(OUT, "score.wav"), score)

    print("voices …")
    n = score.size
    bus = np.zeros(n)
    have_any = False
    for name, kind, at, gain in TAKES:
        p = os.path.join(RAW, name)
        if not os.path.exists(p):
            print(f"  missing {name}; skipping", file=sys.stderr)
            continue
        clip = decode_chain(p, kind)
        # takes arrive around -27 dB RMS; lift them to sit over the bed
        rms = float(np.sqrt(np.mean(clip ** 2))) or 1e-9
        clip = clip * (0.16 / rms)
        clip = np.tanh(clip * 1.1) * 0.92          # soft ceiling, no clipping
        i = int(at * SR)
        j = min(n, i + clip.size)
        if i >= n:
            continue
        bus[i:j] += clip[: j - i] * gain
        have_any = True
        print(f"  {name:12s} {clip.size / SR:6.2f}s at {at:6.1f}s  ({kind})")

    if have_any:
        # duck the bed under the words
        env = smooth((np.abs(bus) > 0.004).astype(np.float64), int(0.35 * SR))
        bed_gain = 1.0 - 0.34 * np.clip(env * 3.0, 0, 1)
        left = score * bed_gain + bus * 0.95
        right = score * bed_gain + bus * 0.90   # a 5% offset reads as a real room
        mix = np.tanh(np.stack([left, right], axis=1) * 1.15) * 0.92
        mix = normalise(mix, 0.94)
        write_wav(os.path.join(OUT, "_mix.wav"), mix)

        ff = ffmpeg()
        subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error",
                        "-i", os.path.join(OUT, "_mix.wav"),
                        "-codec:a", "libmp3lame", "-b:a", "192k",
                        os.path.join(OUT, "the_blue_room.mp3")], check=True)
        print(f"out/the_blue_room.mp3  "
              f"{os.path.getsize(os.path.join(OUT, 'the_blue_room.mp3')) / 1024 / 1024:.1f} MB")

    vera = os.path.join(RAW, "vera_01.mp3")
    if os.path.exists(vera):
        clip = decode_chain(vera, "vera")
        rms = float(np.sqrt(np.mean(clip ** 2))) or 1e-9
        clip = np.tanh(clip * (0.15 / rms) * 1.1) * 0.92
        vb = np.zeros(n)
        i = int(40.0 * SR)
        j = min(n, i + clip.size)
        vb[i:j] += clip[: j - i]
        write_wav(os.path.join(OUT, "vera_statement.wav"), normalise(vb, 0.85))
        ff = ffmpeg()
        subprocess.run([ff, "-y", "-hide_banner", "-loglevel", "error",
                        "-i", os.path.join(OUT, "vera_statement.wav"),
                        "-codec:a", "libmp3lame", "-b:a", "160k",
                        os.path.join(OUT, "vera_statement.mp3")], check=True)
        print("out/vera_statement.mp3")


if __name__ == "__main__":
    main()
