"""A 1974-ish synthesiser score: warm pads, a breathy lead, a soft arp,
bass, and the sound of the projector itself."""

from __future__ import annotations

import math
import wave

import numpy as np

SR = 44100
TAU = math.tau

# A Aeolian / C minor family, so it stays melancholy but never dirge-like.
NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def hz(name: str, octave: int) -> float:
    return 440.0 * 2 ** ((NOTE[name] + (octave - 4) * 12 - 9) / 12)


def env(n: int, a: float, d: float, s: float, r: float, dur: float) -> np.ndarray:
    """Simple ADSR over n samples for a note of `dur` seconds."""
    t = np.arange(n) / SR
    e = np.zeros(n)
    ai = int(a * SR)
    di = int(d * SR)
    ri = int(r * SR)
    sus_start = min(n, ai + di)
    if ai:
        e[: min(ai, n)] = np.linspace(0, 1, min(ai, n))
    if di:
        e[ai: sus_start] = np.linspace(1, s, len(e[ai:sus_start])) if sus_start > ai else e[ai:sus_start]
    e[sus_start : n - ri] = s
    if ri and n - ri < n:
        e[max(0, n - ri) :] = np.linspace(s, 0, len(e[max(0, n - ri) :]))
    # release early if the note is shorter than the envelope
    return np.clip(e, 0, 1)


def poly(t: float, f: float, harmonics, drift=0.0) -> np.ndarray:
    x = TAU * f * (t + drift * np.sin(TAU * 0.3 * t))
    return sum(a * np.sin(h * x + p) for h, a, p in harmonics)


def place(buf: np.ndarray, x: np.ndarray, at: float, gain=1.0, pan=0.0):
    if at < 0:
        # trim the head of the note rather than starting it early
        trim = int(-at * SR)
        if trim >= len(x):
            return
        x = x[trim:]
        at = 0.0
    i = int(at * SR)
    if i < 0 or i >= len(buf):
        return
    n = min(len(x), len(buf) - i)
    if n <= 0:
        return
    l = math.sqrt(0.5 * (1 - pan))
    r = math.sqrt(0.5 * (1 + pan))
    buf[i : i + n, 0] += x[:n] * gain * l * 1.414
    buf[i : i + n, 1] += x[:n] * gain * r * 1.414


def pad(buf, t0, dur, notes, gain=0.16, bright=1.0, pan=0.0, detune=0.004):
    n = int(dur * SR)
    t = np.arange(n) / SR
    e = env(n, 1.1, 1.4, 0.72, 1.6, dur)
    x = np.zeros(n)
    for k, f in enumerate(notes):
        harms = [(1, 0.55, 0.0), (2, 0.22 * bright, k * 0.7), (3, 0.10 * bright, k * 1.3), (4, 0.05 * bright, k * 2.1)]
        x += poly(t, f * (1 + detune * math.sin(k * 2.1)), harms)
        x += poly(t, f * (1 - detune), harms) * 0.7
    place(buf, x * e, t0, gain, pan)


def lead(buf, t0, dur, f, gain=0.13, pan=0.05, vib=0.006, attack=0.06):
    n = int(dur * SR)
    t = np.arange(n) / SR
    e = env(n, attack, 0.35, 0.62, 0.5, dur)
    vibx = 1 + vib * np.sin(TAU * 5.2 * t) * np.clip(t / 0.4, 0, 1)
    x = (
        np.sin(TAU * f * vibx * t) * 0.9
        + np.sin(TAU * 2 * f * t) * 0.16
        + np.sin(TAU * 3 * f * t) * 0.06
    )
    # a breath of noise for the "air" of an old lead patch
    rng = np.random.default_rng(int(t0 * 100))
    x += rng.normal(0, 0.02, n) * np.clip(t / 0.2, 0, 1)
    place(buf, x * e, t0, gain, pan)


def pluck(buf, t0, f, gain=0.07, pan=0.0, dur=0.7):
    n = int(dur * SR)
    t = np.arange(n) / SR
    e = np.exp(-t * 4.2)
    x = np.sin(TAU * f * t) * 0.7 + np.sin(TAU * 2 * f * t) * 0.2 + np.sin(TAU * 3.01 * f * t) * 0.1
    place(buf, x * e, t0, gain, pan)


def bass(buf, t0, dur, f, gain=0.20, pan=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    e = env(n, 0.02, 0.4, 0.5, 0.25, dur)
    x = np.sin(TAU * f * t) * 0.8 + np.sin(TAU * 2 * f * t) * 0.18 + np.sin(TAU * 0.5 * f * t) * 0.12
    place(buf, x * e, t0, gain, pan)


def noise_band(n, lo, hi, seed, tilt=0.0):
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 1, n)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    m = np.ones_like(f)
    m[f < lo] = 0
    m[f > hi] = 0
    if tilt:
        m *= 1 / (1 + (f / max(1, hi * 0.5)) ** tilt * 6)
    X *= m
    y = np.fft.irfft(X, n)
    y /= (np.max(np.abs(y)) + 1e-9)
    return y


def swell(buf, t0, dur, lo, hi, gain=0.09, pan=0.0, seed=1, attack=0.7):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = noise_band(n, lo, hi, seed)
    e = env(n, attack, 0.5, 0.8, 0.8, dur)
    place(buf, x * e, t0, gain, pan)


def waves_loop(buf, t0, dur, gain=0.05):
    """Slow, breathy surf: filtered noise with a long LFO."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = noise_band(n, 80, 900, 77, tilt=1.5)
    lfo = 0.55 + 0.45 * np.sin(TAU * t / 7.3 + 0.4) ** 2
    e = env(n, 1.5, 1.0, 0.7, 2.0, dur)
    place(buf, x * e * lfo, t0, gain, 0.0)


def projector_hum(buf, duration, gain=0.012):
    n = int(duration * SR)
    t = np.arange(n) / SR
    hum = 0.5 * np.sin(TAU * 50 * t) + 0.25 * np.sin(TAU * 100 * t) + 0.12 * np.sin(TAU * 150 * t)
    flutter = 1 + 0.15 * np.sin(TAU * 0.7 * t) + 0.08 * np.sin(TAU * 2.3 * t)
    x = hum * flutter * gain
    buf[:n, 0] += x
    buf[:n, 1] += x * 0.95


def hiss(buf, duration, gain=0.010):
    n = int(duration * SR)
    x = noise_band(n, 2000, 15000, 5)
    buf[:n, 0] += x * gain
    buf[:n, 1] += noise_band(n, 2000, 15000, 6) * gain


def gate_click(buf, at, gain=0.035):
    n = int(0.045 * SR)
    t = np.arange(n) / SR
    x = np.sin(TAU * 90 * t) * np.exp(-t * 90) + np.random.default_rng(int(at * 7)).normal(0, 0.25, n) * np.exp(-t * 140)
    place(buf, x, at, gain, 0.0)


def script_from_shots():
    from shots import SHOTS, TITLE_DUR, END_DUR

    t = TITLE_DUR
    marks = {}
    for s in SHOTS:
        marks[s["id"]] = (t, s["dur"], s["src"])
        t += s["dur"]
    marks["end"] = (t, END_DUR, "end")
    return marks, TITLE_DUR


SHOT_ALIASES = {
    # the score was sketched against an earlier numbering of the cut
    "b01": ["s01", "s02"],
    "b02": ["s03", "s04"],
    "b03": ["s05", "s06"],
    "b04": ["s07"],
    "b05": ["s08", "s09", "s10"],
    "b06": ["s11", "s12"],
    "b07": ["s13", "s14"],
    "b08": ["s15", "s16"],
    "b09": ["s17", "s18"],
}
# anything the score asks for by an old name lands on the first matching shot
_ALIAS = {old: new for old, news in SHOT_ALIASES.items() for new in news}


def _fill_aliases(at):
    for new in list(at):
        at.setdefault(new, at[new])
    for old, news in SHOT_ALIASES.items():
        if old not in at:
            at[old] = at.get(news[0], 0.0)


def write(path, duration, fps):
    n = int(duration * SR)
    buf = np.zeros((n, 2), dtype=np.float64)

    marks, title_d = script_from_shots()
    at = {k: v[0] for k, v in marks.items()}
    _fill_aliases(at)

    C2, D2, E2, F2, G2, A2, B2 = (hz(nm, 2) for nm in ("C", "D", "E", "F", "G", "A", "B"))
    C3, D3, E3, F3, G3, A3, B3 = (hz(nm, 3) for nm in ("C", "D", "E", "F", "G", "A", "B"))
    C4, D4, E4, F4, G4, A4, B4 = (hz(nm, 4) for nm in ("C", "D", "E", "F", "G", "A", "B"))
    C5, D5, E5, G5, A5 = (hz(nm, 5) for nm in ("C", "D", "E", "G", "A"))

    # ---------------------------------------------------------------- title
    # A slow swell, then the theme stated once, quietly.
    swell(buf, 0.4, 5.0, 300, 2600, 0.05, pan=-0.2, seed=21, attack=2.0)
    pad(buf, 0.0, title_d, [C3, G3, E4, B4 * 0.5], gain=0.15, bright=0.8)
    pad(buf, 2.0, title_d - 2.0, [C3, G3, E4], gain=0.10, bright=0.5)
    theme = [(C5, 0), (B4, 0.9), (G4, 1.8), (E4, 2.8), (G4, 3.6), (A4, 4.6), (G4, 5.6)]
    for f, dt in theme:
        lead(buf, 2.2 + dt, 1.5, f, gain=0.085, pan=0.1)
    for i in range(8):
        pluck(buf, 3.0 + i * 0.72, [C5, E5, G5, B4][i % 4], gain=0.032, pan=-0.35 + 0.1 * i)
    bass(buf, 2.0, 6.0, C2, gain=0.16)

    # ------------------------------------------------------------- the handover
    pad(buf, at["s01"], 9.2, [C3, G3, E4], gain=0.13)
    pad(buf, at["s01"] + 3.5, 6.0, [A2 * 2, E3, C4], gain=0.09, bright=0.6)
    waves_loop(buf, at["s01"] - 1.0, 15.0, 0.045)
    for f, dt, d in [(E5, 0.6, 1.8), (D5, 2.4, 1.5), (C5, 4.0, 2.2)]:
        lead(buf, at["s01"] + dt, d, f, gain=0.06, pan=-0.1)
    bass(buf, at["s01"], 9.0, C2 * 0.5 * 2, gain=0.10)

    pad(buf, at["s02"], 6.7, [A2, E3, C4, A4 * 0.5], gain=0.14, bright=0.7)
    for i in range(6):
        pluck(buf, at["s02"] + 0.8 + i * 0.85, [A4, C5, E5, A5][i % 4], gain=0.028, pan=0.2)

    # --------------------------------------------------------------- the detail
    pad(buf, at["s03"], 5.7, [E3, B3, G4], gain=0.11, bright=0.45)
    hold = []
    for i in range(5):
        hold.append((G5 if i % 2 == 0 else E5, 0.1 + i * 1.05))
    for f, dt in hold:
        lead(buf, at["s03"] + dt, 0.9, f, gain=0.05, vib=0.004)

    # ------------------------------------------------------------------ the carry
    pad(buf, at["s04"], 8.7, [C3, G3, E4, D4], gain=0.13, bright=0.9)
    bass(buf, at["s04"], 8.6, C2, gain=0.12)
    for i in range(12):
        pluck(buf, at["s04"] + 0.4 + i * 0.66, [C5, E5, G5, D5, C5, E5][i % 6], gain=0.026, pan=-0.4 + (i % 4) * 0.22)
    lead(buf, at["s04"] + 3.0, 2.4, G4, gain=0.05)
    lead(buf, at["s04"] + 5.6, 2.6, E4, gain=0.05)

    # ------------------------------------------------------------------ the storm
    swell(buf, at["s05"] - 0.6, 8.0, 60, 1400, 0.10, seed=31, attack=0.5)
    pad(buf, at["s05"], 7.7, [A2, E3, A3, C4], gain=0.17, bright=1.2)
    bass(buf, at["s05"], 7.5, A2 * 0.5, gain=0.18)
    # tension: repeated low notes
    for i in range(14):
        bass(buf, at["s05"] + i * 0.5, 0.45, A2 * 0.5 * (1 if i % 4 else 0.94), gain=0.07)
    # the gust rips the lantern out: a screech of filtered noise + a stab
    swell(buf, at["s05"] + 5.2, 1.6, 900, 6000, 0.10, seed=41, attack=0.05)
    pad(buf, at["s05"] + 5.4, 2.2, [A2, C3, E3], gain=0.13, bright=1.4)

    swell(buf, at["s06"] - 0.2, 5.4, 100, 3000, 0.09, seed=51, attack=0.3)
    pad(buf, at["s06"], 5.2, [A2, E3, B3], gain=0.12, bright=0.5)
    bass(buf, at["s06"], 5.0, A2 * 0.5, gain=0.14)

    # ------------------------------------------------------------------- the dark
    pad(buf, at["s07"], 8.2, [D3, A3, F4], gain=0.15, bright=0.35)
    bass(buf, at["s07"], 8.0, D2, gain=0.12)
    lead(buf, at["s07"] + 1.2, 2.6, A4, gain=0.045, vib=0.008)
    lead(buf, at["s07"] + 4.2, 2.6, F4, gain=0.042, vib=0.008)
    swell(buf, at["s08"] - 0.2, 4.4, 200, 1200, 0.05, seed=61, attack=1.2)
    pad(buf, at["s08"], 4.2, [D3, F3, A3], gain=0.10, bright=0.25)

    # -------------------------------------------------------------- the answer
    # the dark lifts: a major lift, high and open
    pad(buf, at["s09"] - 0.5, 8.7, [F3, C4, A4], gain=0.16, bright=1.0)
    pad(buf, at["s09"] + 0.5, 7.5, [F3, A3, C4, G4], gain=0.10, bright=0.7)
    bass(buf, at["s09"], 8.0, F2, gain=0.15)
    for i in range(10):
        pluck(buf, at["s09"] + 0.6 + i * 0.72, [F4, A4, C5, G4][i % 4], gain=0.03, pan=-0.3 + 0.2 * (i % 3))
    lead(buf, at["s09"] + 1.4, 2.0, C5, gain=0.06)
    lead(buf, at["s09"] + 3.6, 2.2, A4, gain=0.06)
    lead(buf, at["s09"] + 5.6, 2.0, G4, gain=0.055)

    pad(buf, at["s10"], 5.2, [F3, C4, A4, G4], gain=0.13, bright=0.8)
    for i in range(5):
        pluck(buf, at["s10"] + 0.4 + i * 0.8, [C5, D5, F4, A4][i % 4], gain=0.025)

    # --------------------------------------------------------------- the town
    pad(buf, at["s11"], 8.7, [C3, G3, E4], gain=0.13, bright=0.8)
    bass(buf, at["s11"], 8.5, C2, gain=0.11)
    # the town lights up: a rising figure
    for i, f in enumerate([C4, D4, E4, G4, A4, C5, D5, E5]):
        lead(buf, at["s11"] + 1.0 + i * 0.85, 1.0, f, gain=0.055, pan=-0.2 + i * 0.06)
    pad(buf, at["s12"], 4.7, [C3, G3, E4, B4 * 0.5], gain=0.14, bright=0.9)
    lead(buf, at["s12"] + 0.4, 3.4, E5, gain=0.06, vib=0.007)

    # ------------------------------------------------------------- first light
    # home key, bigger: the theme, then a restatement a fourth up
    pad(buf, at["s13"] - 0.4, 9.4, [C3, G3, E4, B4 * 0.5], gain=0.16, bright=1.0)
    pad(buf, at["s13"] + 0.4, 8.4, [C3, G3, D4, E4], gain=0.10, bright=0.8)
    bass(buf, at["s13"], 9.0, C2, gain=0.14)
    for f, dt in [(C5, 0.8), (B4, 1.9), (G4, 3.0), (E4, 4.0), (G4, 5.0), (A4, 6.0), (G4, 7.0)]:
        lead(buf, at["s13"] + dt, 1.6, f, gain=0.06, pan=0.1)
    for i in range(9):
        pluck(buf, at["s13"] + 1.0 + i * 0.8, [G5, C5, E5, G5, D5][i % 5], gain=0.024, pan=0.3)

    pad(buf, at["s14"], 5.2, [F3, C4, A4], gain=0.15, bright=1.1)
    pad(buf, at["s14"], 5.2, [C3, G3, E4], gain=0.10, bright=0.7)
    for f, dt in [(A4, 0.4), (C5, 1.8), (E5, 3.2)]:
        lead(buf, at["s14"] + dt, 1.8, f, gain=0.06)

    # --------------------------------------------------------------- the end card
    e0 = at["end"]
    pad(buf, e0 - 0.4, 13.5, [C3, G3, E4, C5], gain=0.17, bright=0.9)
    pad(buf, e0 + 1.2, 11.0, [G3, D4, B4], gain=0.09, bright=0.6)
    bass(buf, e0, 12.0, C2, gain=0.13)
    lead(buf, e0 + 1.0, 2.4, G4, gain=0.055)
    lead(buf, e0 + 3.4, 2.4, E4, gain=0.05)
    lead(buf, e0 + 5.8, 5.0, C4, gain=0.06)
    for i in range(12):
        pluck(buf, e0 + 1.0 + i * 0.85, [C5, E5, G5, C5][i % 4], gain=0.020 * (1 - i / 14), pan=0.2)

    # ------------------------------------------------------------ the projector
    projector_hum(buf, duration)
    hiss(buf, duration)
    # gate clicks at the cut points
    from shots import SHOTS as _SHOTS

    cuts = [0.0, title_d] + [at[s["id"]] for s in _SHOTS] + [at["end"]]
    for i, c in enumerate(cuts):
        gate_click(buf, c - 0.02, 0.035)
    # a splice blip on the first cut, and a soft one on the last
    gate_click(buf, title_d - 0.05, 0.05)

    # ------------------------------------------------------------- mix and print
    buf = np.tanh(buf * 1.25) / 1.25

    # tape wow and flutter: a slow, uneven delay on the whole bed
    n = len(buf)
    t = np.arange(n) / SR
    wow = 0.006 * np.sin(TAU * 0.31 * t) + 0.0022 * np.sin(TAU * 1.7 * t + 1.0)
    offsets = (wow * SR).astype(np.int32)
    idx = np.clip(np.arange(n) + offsets, 0, n - 1)
    buf = buf[idx]

    # gentle low roll-off
    X = np.fft.rfft(buf, axis=0)
    f = np.fft.rfftfreq(n, 1 / SR)[:, None]
    X *= 1 / (1 + (f / 12000) ** 2)
    buf = np.fft.irfft(X, n, axis=0)

    # normalise to a comfortable, old-television level
    peak = np.max(np.abs(buf))
    buf = buf / (peak + 1e-9) * 0.82
    # soft clip, then a fade at the very head and tail
    buf = np.tanh(buf * 1.05) * 0.92
    fade = int(0.6 * SR)
    buf[:fade] *= np.linspace(0, 1, fade)[:, None]
    buf[-fade:] *= np.linspace(1, 0, fade)[:, None]

    pcm = (np.clip(buf, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return path
