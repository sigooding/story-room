"""PORCHLIGHT — the score, synthesised.

A small 1974 ensemble: two detuned polysynth pads, a breathy flute lead, a
celesta, a sine bass, and the occupation itself as sound design — a 60 Hz-ish
carrier under everything, a seam every eleven minutes, tape hiss, projector
hum and gate clicks on the cuts. Everything is generated; no samples.
"""

from __future__ import annotations

import math
import os
import wave

import numpy as np

from shots_ph import SHOTS, TITLE_DUR, END_DUR, DURATION, timeline

SR = 44100
RNG = np.random.default_rng(1974)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def env(n: int, a: float, d: float, s: float, r: float, dur: float) -> np.ndarray:
    """ADSR over ``n`` samples, with the segments clamped to the note length.

    Previously a long attack/decay/release could exceed the note, the sustain
    segment collapsed to one sample and the voice decayed to nothing — which is
    why the pads drained away between shots.
    """
    n = max(1, int(n))
    a_n = max(1, int(min(a, dur * 0.4) * SR))
    d_n = max(1, int(min(d, dur * 0.25) * SR))
    r_n = max(1, int(min(max(r, 0.04), dur * 0.5) * SR))
    a_n = min(a_n, n)
    d_n = min(d_n, n - a_n) if n - a_n > 0 else 0
    r_n = min(r_n, max(0, n - a_n - d_n))
    s_n = max(0, n - a_n - d_n - r_n)
    parts = [
        np.linspace(0, 1, a_n, endpoint=False),
        np.linspace(1, s, d_n, endpoint=False) if d_n else np.zeros(0),
        np.full(s_n, s),
        np.linspace(s, 0, r_n, endpoint=False) if r_n else np.zeros(0),
    ]
    out = np.concatenate(parts)
    if len(out) < n:
        out = np.pad(out, (0, n - len(out)), mode="edge")
    return out[:n]


def place(buf: np.ndarray, x: np.ndarray, at: float, gain=1.0, pan=0.0):
    i0 = int(at * SR)
    if i0 >= buf.shape[0] or i0 + len(x) <= 0:
        return
    x = x[: buf.shape[0] - i0]
    if len(x) <= 0:
        return
    l = math.sqrt(max(0.0, 0.5 * (1 - pan)))
    r = math.sqrt(max(0.0, 0.5 * (1 + pan)))
    buf[i0:i0 + len(x), 0] += x * gain * l
    buf[i0:i0 + len(x), 1] += x * gain * r


def n_s(dur: float) -> int:
    return max(1, int(dur * SR))


def notes(name: str) -> np.ndarray:
    base = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5,
            "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
    p, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((base[p] + (o - 4) * 12 - 9) / 12)


# ---------------------------------------------------------------------------
# Voices
# ---------------------------------------------------------------------------

def pad(buf, t0, dur, chord, gain=0.10, bright=0.5, pan=0.0, detune=5.0):
    """Two detuned saw-ish oscillators per voice, with a slow swell."""
    n = n_s(dur)
    t = np.arange(n) / SR
    mix = np.zeros(n)
    for i, nm in enumerate(chord):
        f = notes(nm)
        for d in (-detune, detune * 0.7):
            ph = (f + d) * t + RNG.random() * 0.4
            saw = 2 * ((ph) % 1.0) - 1
            mix += saw * (0.6 if i == 0 else 0.35)
        # a soft sub for weight
        mix += np.sin(2 * np.pi * f * 0.5 * t) * 0.10
    # gentle lowpass by cumulative smoothing (cheap, and it sounds like tape)
    k = max(1, int(SR / (900 + 2600 * bright)))
    kernel = np.ones(k) / k
    mix = np.convolve(mix, kernel, mode="same")
    e = env(n, dur * 0.22, dur * 0.18, 0.88, dur * 0.18, dur)
    place(buf, mix * e * gain / max(1, len(chord)), t0, 1.0, pan)


def lead(buf, t0, dur, nm, gain=0.09, pan=0.08, vib=0.004, attack=0.09, breath=0.5):
    """A breathy flute: sine plus filtered noise, with delayed vibrato."""
    n = n_s(dur)
    t = np.arange(n) / SR
    f = notes(nm)
    v = np.sin(2 * np.pi * f * (1 + vib * np.sin(2 * np.pi * 5.1 * t)) * t)
    v += 0.25 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 3)
    nz = RNG.standard_normal(n)
    k = max(3, int(SR / 2400))
    nz = np.convolve(nz, np.ones(k) / k, mode="same")
    mix = (v + nz * breath * 0.5)
    mix = mix / max(1e-6, np.max(np.abs(mix)))
    e = env(n, attack, 0.15, 0.65, max(0.12, dur * 0.3), dur)
    place(buf, mix * e * gain, t0, 1.0, pan)


def celesta(buf, t0, nm, gain=0.055, pan=0.0, dur=1.6):
    n = n_s(dur)
    t = np.arange(n) / SR
    f = notes(nm)
    v = (np.sin(2 * np.pi * f * t) * np.exp(-t * 3.4)
         + 0.42 * np.sin(2 * np.pi * f * 3.02 * t) * np.exp(-t * 8.5)
         + 0.18 * np.sin(2 * np.pi * f * 5.9 * t) * np.exp(-t * 15))
    place(buf, v * gain, t0, 1.0, pan)


def bass(buf, t0, dur, nm, gain=0.16, pan=0.0):
    n = n_s(dur)
    t = np.arange(n) / SR
    f = notes(nm)
    v = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 2)
    e = env(n, min(0.08, dur * 0.2), 0.12, 0.7, min(0.2, dur * 0.4), dur)
    place(buf, v * e * gain, t0, 1.0, pan)


def noise_band(n, lo, hi, tilt=0.0):
    nz = RNG.standard_normal(n)
    S = np.fft.rfft(nz)
    f = np.fft.rfftfreq(n, 1 / SR)
    band = np.clip((f - lo) / (hi - lo + 1e-6), 0, 1)
    band = np.sin(band * np.pi / 2) ** 2
    band[f < lo * 0.7] = 0
    S = S * band
    out = np.fft.irfft(S, n)
    out = out / max(1e-6, np.max(np.abs(out)))
    if tilt:
        out = out + tilt * np.roll(out, 1)
    return out


def swell(buf, t0, dur, lo, hi, gain=0.06, pan=0.0, attack=0.8, tilt=0.0):
    n = n_s(dur)
    x = noise_band(n, lo, hi, tilt)
    e = env(n, dur * attack, dur * 0.2, 0.75, dur * (1 - attack - 0.15), dur)
    place(buf, x * e * gain, t0, 1.0, pan)


def carrier(buf, duration, gain=0.05):
    """The occupation: a low carrier with a slow beat, and a seam every 11 min."""
    n = n_s(duration)
    t = np.arange(n) / SR
    hum = (np.sin(2 * np.pi * 57.0 * t) * 0.6
           + np.sin(2 * np.pi * 57.0 * 2.01 * t) * 0.22
           + np.sin(2 * np.pi * 114.3 * t) * 0.10)
    beat = 0.72 + 0.28 * np.sin(2 * np.pi * t / 11.0)
    # the seam: nine seconds of silence in the carrier every eleven minutes
    seam = np.zeros(n)
    for k in range(int(duration / 660) + 2):
        a = 660 * k + 655
        b = a + 9
        i0, i1 = max(0, int(a * SR)), min(n, int(b * SR))
        if i1 > i0:
            seam[i0:i1] = 1
    hum = hum * beat * (1 - 0.92 * seam)
    place(buf, hum * gain, 0.0, 1.0, 0.0)


def hiss(buf, duration, gain=0.006):
    n = n_s(duration)
    nz = RNG.standard_normal(n)
    nz = np.convolve(nz, np.ones(3) / 3, mode="same")
    place(buf, nz * gain, 0.0, 1.0, 0.0)


def projector(buf, duration, gain=0.006):
    n = n_s(duration)
    t = np.arange(n) / SR
    hum = np.sin(2 * np.pi * 50 * t) * 0.5 + np.sin(2 * np.pi * 100 * t) * 0.18
    place(buf, hum * gain * (0.8 + 0.2 * np.sin(2 * np.pi * 0.31 * t)), 0.0, 1.0, -0.1)


def gate_click(buf, at, gain=0.05):
    n = n_s(0.05)
    rng = np.random.default_rng(int(at * 1000) + 7)
    x = rng.standard_normal(n) * np.exp(-np.arange(n) / (SR * 0.004))
    place(buf, x * gain, at, 1.0, rng.uniform(-0.4, 0.4))


def seam_static(buf, at, dur=1.6, gain=0.05):
    n = n_s(dur)
    rng = np.random.default_rng(int(at * 100) + 3)
    nz = rng.standard_normal(n)
    # band-limited snow, with a couple of crackles
    k = max(1, int(SR / 5200))
    nz = np.convolve(nz, np.ones(k) / k, mode="same")
    e = env(n, 0.02, 0.05, 0.5, dur * 0.4, dur)
    place(buf, nz * e * gain, at, 1.0, 0.0)


# ---------------------------------------------------------------------------
# Cueing against the cut
# ---------------------------------------------------------------------------

def build(duration: float | None = None, beds=()) -> np.ndarray:
    dur = duration or DURATION
    buf = np.zeros((n_s(dur), 2), dtype=np.float64)

    # ducking: the picture's own sound design gets out of the narrator's way
    duck = np.ones(n_s(dur), dtype=np.float64)
    for (a, b, wav) in beds:
        i0, i1 = max(0, int((a - 0.25) * SR)), min(len(duck), int((b + 0.55) * SR))
        ramp_n = max(1, int(0.35 * SR))
        seg = np.ones(i1 - i0)
        into = min(ramp_n, i1 - i0)
        seg[:into] = np.linspace(1.0, 0.45, into)
        out_n = min(ramp_n, i1 - i0)
        seg[-out_n:] = np.minimum(seg[-out_n:], np.linspace(0.45, 1.0, out_n))
        duck[i0:i1] = np.minimum(duck[i0:i1], seg)

    # the bed
    carrier(buf, dur, gain=0.036)
    hiss(buf, dur, gain=0.0055)
    projector(buf, dur, gain=0.0045)

    T = TITLE_DUR
    # --- title: a warm open fifth, sunlight through dust
    pad(buf, 0.4, 9.0, ["D3", "A3", "D4", "F#4"], gain=0.24, bright=0.55, pan=-0.2)
    for i, nm in enumerate(["D4", "F#4", "A4", "D5"]):
        celesta(buf, 1.4 + i * 0.9, nm, gain=0.045, pan=0.3 - 0.2 * i)
    lead(buf, 4.2, 4.4, "A4", gain=0.075, breath=0.55)

    # --- s01/s02: the window, the town out there that is not ours
    # the title chord is handed over, not dropped: a sustained bed carries the
    # cold open (pads are quiet per-voice, so this reads as a held low chord)
    pad(buf, 4.6, 13.4, ["D3", "A3", "D4"], gain=0.52, bright=0.24, pan=0.0)
    pad(buf, T + 0.2, 12.0, ["D3", "A3", "F4"], gain=0.26, bright=0.26, pan=0.15)
    bass(buf, T + 0.5, 7.6, "D2", gain=0.16)
    for i, nm in enumerate(["D5", "C5", "A4", "F4"]):
        celesta(buf, T + 1.8 + i * 1.7, nm, gain=0.035, pan=(-0.4) ** i * 0.5)
    swell(buf, T + 6.0, 8.0, 200, 1800, gain=0.03, pan=0.4)

    # --- s03/s04: the porch and the rule
    pad(buf, T + 12.0, 12.0, ["Bb2", "F3", "D4"], gain=0.32, bright=0.22, pan=-0.15)
    lead(buf, T + 13.4, 6.2, "D4", gain=0.070, breath=0.6, pan=-0.05)
    bass(buf, T + 12.5, 10.5, "Bb1", gain=0.15)
    for i, nm in enumerate(["D4", "F4", "Gb4", "F4", "D4"]):
        celesta(buf, T + 19.0 + i * 1.5, nm, gain=0.030, pan=0.2)

    # --- s05/s06 kitchen: dry, domestic, a little wry
    pad(buf, T + 24.0, 11.0, ["G2", "D3", "Bb3"], gain=0.30, bright=0.25, pan=0.12)
    bass(buf, T + 24.3, 10.6, "G1", gain=0.15)
    for i in range(8):
        nm = ["G4", "Bb4", "D5", "Bb4"][i % 4]
        celesta(buf, T + 25.2 + i * 1.15, nm, gain=0.026, pan=0.15)

    # --- s07/s08 mother: the saddest, simplest thing in the film
    pad(buf, T + 35.0, 13.0, ["F2", "C3", "A3"], gain=0.25, bright=0.18, pan=-0.25)
    lead(buf, T + 36.4, 11.2, "C4", gain=0.060, breath=0.62, vib=0.0026, pan=0.0)
    for i, nm in enumerate(["F4", "A4", "C5", "A4", "F4"]):
        celesta(buf, T + 37.0 + i * 2.0, nm, gain=0.028, pan=0.35 - 0.15 * i)

    # --- s09/s10 courthouse: the music goes flat and official
    pad(buf, T + 47.5, 12.0, ["Db3", "Ab3", "Db4", "E4"], gain=0.26, bright=0.35, pan=0.2)
    bass(buf, T + 47.6, 11.4, "Db2", gain=0.17)
    for i in range(9):
        celesta(buf, T + 48.0 + i * 1.2, ["Db4", "E4", "Ab4"][i % 3], gain=0.020, pan=0.0)

    # --- s11/s12 barn: work music, muted and hopeful
    pad(buf, T + 59.0, 14.0, ["G2", "D3", "G3"], gain=0.22, bright=0.28, pan=-0.1)
    bass(buf, T + 59.2, 6.0, "G1", gain=0.16)
    bass(buf, T + 65.2, 6.0, "F1", gain=0.15)
    for i in range(10):
        nm = ["G4", "D5", "B4", "D5"][i % 4]
        celesta(buf, T + 59.4 + i * 1.3, nm, gain=0.024, pan=-0.25 + 0.05 * i)

    # --- s13/s14 tower: rain, and something patient in the dark
    swell(buf, T + 72.5, 9.0, 120, 900, gain=0.05, pan=-0.3)
    pad(buf, T + 72.8, 9.0, ["E2", "B2", "G3"], gain=0.26, bright=0.12, pan=-0.2)
    seam_static(buf, T + 74.0, 1.4, gain=0.045)
    seam_static(buf, T + 79.0, 1.2, gain=0.035)

    # --- s15/s16 porches: the seam, and the county heard in it
    pad(buf, T + 83.0, 10.0, ["A2", "E3", "A3", "C4"], gain=0.30, bright=0.22, pan=0.1)
    lead(buf, T + 84.2, 8.4, "E4", gain=0.068, breath=0.7, pan=0.1)
    seam_static(buf, T + 83.4, 2.0, gain=0.055)
    seam_static(buf, T + 85.6, 1.8, gain=0.040)

    # --- s17/s18 the listener: no music, a pressure
    swell(buf, T + 94.0, 11.0, 60, 420, gain=0.075, pan=0.0, attack=0.5)
    pad(buf, T + 95.0, 9.0, ["Eb2", "Bb2"], gain=0.20, bright=0.05, pan=0.0)
    seam_static(buf, T + 97.5, 1.2, gain=0.030)

    # --- s19 the signal drops: static blooms in the music's place
    seam_static(buf, T + 105.0, 2.2, gain=0.06)
    pad(buf, T + 106.2, 4.0, ["A2", "E3", "A3"], gain=0.22, bright=0.30, pan=-0.1)

    # --- s20-s22 the answer: four porch lights, four small chimes
    for i, nm in enumerate(["A4", "C#5", "E5", "A5"]):
        celesta(buf, T + 110.0 + i * 3.0, nm, gain=0.055, pan=-0.4 + 0.28 * i, dur=2.8)
    pad(buf, T + 109.8, 10.0, ["A2", "E3", "A3", "C#4", "E4"], gain=0.26, bright=0.40, pan=0.0)
    bass(buf, T + 110.0, 9.6, "A1", gain=0.14)

    # --- s23: the signal again, but this time we mean it
    seam_static(buf, T + 119.6, 1.6, gain=0.05)
    pad(buf, T + 120.0, 4.0, ["F2", "C3", "A3"], gain=0.28, bright=0.28, pan=0.1)

    # --- s24 the door: the close
    pad(buf, T + 124.0, 10.0, ["D3", "A3", "F#4", "D5"], gain=0.26, bright=0.30, pan=0.0)
    lead(buf, T + 128.6, 4.0, "A4", gain=0.052, breath=0.5, vib=0.0045)
    bass(buf, T + 124.5, 9.0, "D2", gain=0.14)

    # --- end card: one lamp, one held chord, then out
    pad(buf, T + 133.0, 12.0, ["D3", "A3", "D4", "F#4", "A4"], gain=0.38, bright=0.30, pan=0.0)
    lead(buf, T + 134.0, 6.0, "D5", gain=0.070, breath=0.55, vib=0.0035)
    celesta(buf, T + 135.0, "F#5", gain=0.032, pan=0.15, dur=3.0)
    celesta(buf, T + 137.5, "A5", gain=0.028, pan=-0.1, dur=3.4)
    bass(buf, T + 134.0, 10.0, "D2", gain=0.16)

    # --- gate clicks on every cut
    for (sid, t0, d, s) in timeline():
        gate_click(buf, t0 + 0.015, gain=0.022)

    # --- under the voice-over everything steps back; the carrier stays audible
    buf *= duck[:, None]
    for (a, b, wav) in beds:
        i0, i1 = max(0, int(a * SR)), min(len(buf), int(b * SR))
        if i1 > i0:
            buf[i0:i1] *= 0.72

    # --- tape wow and flutter, then a gentle top-end roll-off
    return master(buf)


def master(buf: np.ndarray) -> np.ndarray:
    n = buf.shape[0]
    t = np.arange(n) / SR
    wow = 1.0 + 0.0016 * np.sin(2 * np.pi * 0.55 * t) + 0.0006 * np.sin(2 * np.pi * 6.1 * t)
    idx = np.clip((np.arange(n) * wow).astype(np.int64), 0, n - 1)
    buf = buf[idx]

    # high shelf down: a 1974 optical transfer
    k = int(SR / 11000)
    kernel = np.ones(k) / k
    for c in (0, 1):
        buf[:, c] = np.convolve(buf[:, c], kernel, mode="same")

    # a touch of print-through and room
    for c in (0, 1):
        d = int(0.09 * SR)
        echo = np.zeros_like(buf[:, c])
        echo[d:] = buf[:-d, c] * 0.18
        buf[:, c] += echo

    # normalise to -3 dBFS, then fade the top and tail
    peak = np.max(np.abs(buf))
    if peak > 0:
        buf *= (10 ** (-3 / 20)) / peak
    fade_in = int(0.9 * SR)
    fade_out = int(2.6 * SR)
    buf[:fade_in] *= np.linspace(0, 1, fade_in)[:, None]
    buf[-fade_out:] *= np.linspace(1, 0, fade_out)[:, None]
    return buf


def write(path: str, duration: float | None = None, beds=()):
    buf = build(duration, beds)
    data = (np.clip(buf, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    return path


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "score.wav")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    print(write(out))
