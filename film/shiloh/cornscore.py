"""NUMBER FOUR WITH A BULLET — the 1965 score, synthesised.

No samples, no credits: every instrument here is built from oscillators,
noise and filters. The one that matters is Choir, a formant synth, because
the Shiloh Four have to actually sing.

Key of G. 118 bpm. The changes are I-vi-IV-V, which in 1965 was most of
the Hot Hundred.
"""

from __future__ import annotations

import math

import numpy as np

SR = 48000
BPM = 118.0
BEAT = 60.0 / BPM

# ---------------------------------------------------------------------------
# Pitch
# ---------------------------------------------------------------------------

_NAMES = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5,
          "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}


def hz(note: str) -> float:
    """'G3' -> frequency. A4 = 440."""
    i = 1 if note[1] not in "#b" else 2
    semis = _NAMES[note[:i]] + 12 * (int(note[i:]) + 1)
    return 440.0 * 2 ** ((semis - 69) / 12.0)


# The progression, one chord per bar, as SATB note names (low to high).
CHORDS = {
    "G":  ["G2", "B3", "D4", "G4"],
    "Em": ["E2", "G3", "B3", "E4"],
    "C":  ["C3", "E3", "G3", "C4"],
    "D":  ["D3", "F#3", "A3", "D4"],
    "Am": ["A2", "C4", "E4", "A4"],
    "Bm": ["B2", "D4", "F#4", "B4"],
}
TURN = ["G", "Em", "C", "D"]


# ---------------------------------------------------------------------------
# Envelopes and helpers
# ---------------------------------------------------------------------------


def _n(dur: float) -> int:
    return max(1, int(round(dur * SR)))


def adsr(dur: float, a=0.01, d=0.08, s=0.7, r=0.25) -> np.ndarray:
    n = _n(dur)
    env = np.zeros(n, dtype=np.float32)
    ai, di = int(a * SR), int(d * SR)
    ri = int(r * SR)
    si = max(0, n - ai - di - ri)
    pos = 0
    if ai:
        env[:ai] = np.linspace(0, 1, ai, dtype=np.float32)
        pos = ai
    if di:
        env[pos:pos + di] = np.linspace(1, s, di, dtype=np.float32)
        pos += di
    if si:
        env[pos:pos + si] = s
        pos += si
    if ri and pos < n:
        env[pos:] = np.linspace(env[pos - 1] if pos else s, 0, n - pos, dtype=np.float32)
    return env


def pluck_env(dur: float, decay: float = 5.0) -> np.ndarray:
    t = np.linspace(0, dur, _n(dur), endpoint=False, dtype=np.float32)
    e = np.exp(-t * decay)
    atk = min(_n(0.004), len(e))
    e[:atk] *= np.linspace(0, 1, atk, dtype=np.float32)
    return e


def _t(dur: float) -> np.ndarray:
    return np.linspace(0, dur, _n(dur), endpoint=False, dtype=np.float32)


def _fftconv(x: np.ndarray, ir: np.ndarray) -> np.ndarray:
    """Convolve and keep the head. These filters are IIR, but each has a
    closed-form impulse response that decays, so truncating it and going
    through the FFT beats a per-sample Python loop by three orders."""
    n = len(x) + len(ir) - 1
    nfft = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)
    return y[: len(x)].astype(np.float32)


def _ir_len(decay_per_sample: float, floor: float = 1e-4, cap: int = 1 << 16) -> int:
    if decay_per_sample <= 0.0 or decay_per_sample >= 1.0:
        return 1
    return int(min(cap, max(1, math.ceil(math.log(floor) / math.log(decay_per_sample)))))


def _onepole_lp(x: np.ndarray, cutoff: float) -> np.ndarray:
    """y[n] = (1-a)x[n] + a y[n-1]; h[k] = (1-a) a^k."""
    a = math.exp(-2 * math.pi * cutoff / SR)
    k = np.arange(_ir_len(a), dtype=np.float32)
    ir = ((1 - a) * a ** k).astype(np.float32)
    return _fftconv(x.astype(np.float32), ir)


def _reson(x: np.ndarray, f0: float, bw: float, gain: float = 1.0) -> np.ndarray:
    """Two-pole resonator — the formant building block.

    H(z) = b0 / (1 - 2r.cos(theta).z^-1 + r^2.z^-2), whose impulse response
    is h[k] = b0 . r^k . sin((k+1)theta) / sin(theta).
    """
    r = math.exp(-math.pi * bw / SR)
    theta = 2 * math.pi * f0 / SR
    st = math.sin(theta)
    if abs(st) < 1e-9:
        return np.zeros_like(x)
    b0 = (1 - r) * math.sqrt(max(0.0, 1 - 2 * r * math.cos(2 * theta) + r * r))
    k = np.arange(min(_ir_len(r), len(x) + 4096), dtype=np.float32)
    ir = (b0 * r ** k * np.sin((k + 1) * theta) / st).astype(np.float32)
    return _fftconv(x.astype(np.float32), ir) * gain


# ---------------------------------------------------------------------------
# Instruments
# ---------------------------------------------------------------------------


def farfisa(f: float, dur: float, amp: float = 0.22) -> np.ndarray:
    """Combo organ: stacked square-ish partials, a little detune, vibrato."""
    t = _t(dur)
    vib = 1.0 + 0.004 * np.sin(2 * math.pi * 5.6 * t)
    out = np.zeros_like(t)
    for mult, w in ((1.0, 1.0), (2.0, 0.55), (3.0, 0.28), (4.0, 0.18), (6.0, 0.09)):
        ph = 2 * math.pi * f * mult * t * vib
        out += w * np.sign(np.sin(ph)) * 0.5 + w * 0.5 * np.sin(ph)
    out /= 3.2
    # the reedy edge
    out = np.tanh(out * 1.6)
    return (out * adsr(dur, a=0.012, d=0.05, s=0.85, r=0.09) * amp).astype(np.float32)


def bari_guitar(f: float, dur: float, amp: float = 0.3) -> np.ndarray:
    """Baritone twang — Karplus-Strong, then a bright pick transient."""
    n = _n(dur)
    L = max(2, int(SR / f))
    rng = np.random.default_rng(int(f * 97) & 0xFFFF)
    buf = rng.standard_normal(L).astype(np.float32)
    buf = _onepole_lp(buf, 4200.0)
    out = np.empty(n, dtype=np.float32)
    idx = 0
    prev = 0.0
    for i in range(n):
        v = buf[idx]
        nxt = 0.5 * (v + prev) * 0.996
        prev = v
        buf[idx] = nxt
        out[i] = v
        idx = (idx + 1) % L
    out *= pluck_env(dur, 2.2)
    return (out * amp).astype(np.float32)


def upright(f: float, dur: float, amp: float = 0.42) -> np.ndarray:
    t = _t(dur)
    body = np.sin(2 * math.pi * f * t) + 0.42 * np.sin(2 * math.pi * 2 * f * t) \
        + 0.14 * np.sin(2 * math.pi * 3 * f * t)
    thump = np.exp(-t * 55.0) * np.sin(2 * math.pi * f * 0.5 * t) * 0.6
    out = (body * pluck_env(dur, 4.2) + thump)
    return (out * amp * 0.5).astype(np.float32)


def vibraphone(f: float, dur: float, amp: float = 0.2) -> np.ndarray:
    t = _t(dur)
    trem = 1.0 + 0.35 * np.sin(2 * math.pi * 4.2 * t)
    out = np.sin(2 * math.pi * f * t) * trem + 0.3 * np.sin(2 * math.pi * 4 * f * t) * np.exp(-t * 9)
    return (out * pluck_env(dur, 1.5) * amp).astype(np.float32)


def strings(f: float, dur: float, amp: float = 0.14) -> np.ndarray:
    """A small, cheap string section: three detuned saws, slow on."""
    t = _t(dur)
    out = np.zeros_like(t)
    for det in (-0.07, 0.0, 0.06):
        ph = (f * (1 + det / 100.0)) * t
        out += 2.0 * (ph - np.floor(ph + 0.5))
    out /= 3.0
    out = _onepole_lp(out, 2400.0)
    return (out * adsr(dur, a=0.45, d=0.3, s=0.8, r=0.6) * amp).astype(np.float32)


def tambourine(dur: float = 0.18, amp: float = 0.2, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(1000 + seed)
    n = _n(dur)
    x = rng.standard_normal(n).astype(np.float32)
    jing = np.zeros(n, dtype=np.float32)
    for f0 in (6200, 8100, 9700, 11500):
        jing += _reson(x, f0, 900.0)
    t = _t(dur)
    return (jing * np.exp(-t * 26.0) * amp * 0.5).astype(np.float32)


def handclap(dur: float = 0.22, amp: float = 0.3, seed: int = 0) -> np.ndarray:
    """Three slapped-together bursts, the 1965 way."""
    rng = np.random.default_rng(2000 + seed)
    n = _n(dur)
    out = np.zeros(n, dtype=np.float32)
    for k, off in enumerate((0.0, 0.009, 0.019)):
        s = int(off * SR)
        if s >= n:
            break
        seg = rng.standard_normal(n - s).astype(np.float32)
        seg = _reson(seg, 1250.0, 1600.0) + 0.6 * _reson(seg, 2400.0, 2200.0)
        seg *= np.exp(-_t((n - s) / SR) * (34.0 + k * 6))
        out[s:] += seg * (1.0 - 0.22 * k)
    return (out * amp * 0.6).astype(np.float32)


def kick(dur: float = 0.3, amp: float = 0.5) -> np.ndarray:
    t = _t(dur)
    f = 115.0 * np.exp(-t * 26.0) + 46.0
    ph = 2 * math.pi * np.cumsum(f) / SR
    return (np.sin(ph) * np.exp(-t * 11.0) * amp).astype(np.float32)


def snare(dur: float = 0.24, amp: float = 0.3, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(3000 + seed)
    n = _n(dur)
    t = _t(dur)
    noise = rng.standard_normal(n).astype(np.float32)
    body = _reson(noise, 1900.0, 2600.0) + 0.5 * np.sin(2 * math.pi * 190 * t)
    return (body * np.exp(-t * 19.0) * amp * 0.6).astype(np.float32)


# ---------------------------------------------------------------------------
# The Shiloh Four
# ---------------------------------------------------------------------------

# Formant tables (F1..F4 in Hz, with relative gains) for the vowels we use.
VOWELS = {
    "oo": [(325, 1.0), (700, 0.20), (2530, 0.04), (3500, 0.02)],
    "oh": [(450, 1.0), (800, 0.38), (2830, 0.05), (3500, 0.02)],
    "ah": [(700, 1.0), (1220, 0.50), (2600, 0.12), (3550, 0.05)],
    "ee": [(270, 1.0), (2290, 0.45), (3010, 0.18), (3500, 0.06)],
}


def _glottis(f: float, dur: float, breath: float, jitter: float, seed: int) -> np.ndarray:
    """A glottal pulse train: the thing a formant filter needs to sound alive."""
    rng = np.random.default_rng(seed)
    n = _n(dur)
    t = _t(dur)
    # slow drift plus a little jitter — nobody holds a note perfectly
    drift = 1.0 + 0.0035 * np.sin(2 * math.pi * 4.6 * t + rng.random() * 6.3)
    drift += jitter * _onepole_lp(rng.standard_normal(n).astype(np.float32), 9.0) * 0.5
    ph = 2 * math.pi * f * np.cumsum(drift) / SR
    # asymmetric pulse: bright, buzzy, closer to a real larynx than a saw
    s = np.sin(ph)
    pulse = np.where(s > 0, np.maximum(s, 0.0) ** 2.2,
                     -0.12 * np.abs(s) ** 1.4).astype(np.float32)
    pulse -= pulse.mean()
    if breath > 0:
        pulse += breath * _onepole_lp(rng.standard_normal(n).astype(np.float32), 3000.0) * 0.7
    return pulse


def voice(f: float, dur: float, vowel: str = "oo", amp: float = 0.18,
          breath: float = 0.05, jitter: float = 0.0012, seed: int = 0,
          attack: float = 0.22, release: float = 0.5) -> np.ndarray:
    """One singer. Glottal source through four formant resonators."""
    src = _glottis(f, dur, breath, jitter, seed)
    out = np.zeros_like(src)
    for f0, g in VOWELS[vowel]:
        out += _reson(src, f0, 95.0 + f0 * 0.055, g)
    out = np.tanh(out * 1.3)
    env = adsr(dur, a=attack, d=0.18, s=0.84, r=release)
    return (out * env * amp).astype(np.float32)


def choir(chord: str, dur: float, vowel: str = "oo", amp: float = 0.16,
          stagger: float = 0.0, parts: int = 4, seed: int = 0) -> np.ndarray:
    """The Shiloh Four. `stagger` lets them enter one at a time, bottom up."""
    notes = CHORDS[chord][:parts]
    offs = [_n(stagger * i) if i else 0 for i in range(len(notes))]
    voices = [voice(hz(nm), dur, vowel, amp=amp, seed=seed * 17 + i,
                    breath=0.04 + 0.012 * i, attack=0.26 + 0.05 * i)
              for i, nm in enumerate(notes)]
    total = max(o + len(v) for o, v in zip(offs, voices))
    out = np.zeros(total, dtype=np.float32)
    for o, v in zip(offs, voices):
        out[o:o + len(v)] += v
    return out


# ---------------------------------------------------------------------------
# Mixing
# ---------------------------------------------------------------------------


class Mix:
    def __init__(self, dur: float):
        self.buf = np.zeros(_n(dur) + SR, dtype=np.float32)

    def add(self, at: float, x: np.ndarray, gain: float = 1.0, pan: float = 0.0):
        i = _n(at)
        if i >= len(self.buf):
            return
        seg = x[: len(self.buf) - i]
        self.buf[i:i + len(seg)] += seg * gain

    def out(self, dur: float) -> np.ndarray:
        return self.buf[: _n(dur)]


def spring_reverb(x: np.ndarray, mix: float = 0.22) -> np.ndarray:
    """A short, boingy plate/spring — comb delays plus a touch of allpass."""
    y = x.copy()
    for delay_ms, g in ((37.0, 0.42), (53.0, 0.36), (71.0, 0.30), (97.0, 0.24)):
        d = int(delay_ms * SR / 1000.0)
        tail = np.zeros_like(x)
        tail[d:] = x[:-d] * g
        for rep in range(2, 5):
            dd = d * rep
            if dd < len(x):
                tail[dd:] += x[:-dd] * (g ** rep)
        y += tail * mix
    return y


def am_radio(x: np.ndarray, drive: float = 1.4) -> np.ndarray:
    """Band-limit and squash, the way a 1965 car speaker did."""
    y = _onepole_lp(x, 4200.0)
    hp = y - _onepole_lp(y, 240.0)
    return np.tanh(hp * drive) * 0.8


def normalise(x: np.ndarray, peak: float = 0.89) -> np.ndarray:
    m = float(np.max(np.abs(x))) or 1.0
    return (x / m * peak).astype(np.float32)
