"""NUMBER FOUR WITH A BULLET — the soundtrack.

The synthesised score, the narration, and the way 1965 would have married them.

Three things make this different from the 1974 films in this repo:

  * The voice chain is magnetic, not optical. A 1965 documentary narration was
    cut to 35mm magnetic film, which is wider and steadier than an optical
    track: more chest, less wow, and consonants that survive.

  * The mix is mono at heart. Most 1965 release prints carried one optical
    track, so the dry signal sits dead centre and only the spring tank is
    allowed to spread. Fold this to mono and nothing disappears, which is the
    test a 1965 dubbing mixer actually had to pass.

  * The score is ducked per take, not per syllable. The narrator speaks in
    continuous paragraphs, so a trapezoid under each take separates the voice
    without the score breathing between words.

    python make_audio_sh.py            # -> out/soundtrack.wav
"""

from __future__ import annotations

import os
import subprocess
import sys
import wave

import numpy as np

import cornmusic
import cornscore as cs
from cornscore import SR
from shots_sh import VO_AT, NARRATION, total_duration

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio")
OUT = os.path.join(HERE, "out")
CACHE = os.path.join(OUT, "voice")

# Levels, set by ear and then measured. See the report this script prints.
VOICE_RMS = 0.105      # every take lifted to one loudness
DUCK_TO = 0.45         # the score under narration
DUCK_IN = 0.30         # seconds of ramp before a take
DUCK_OUT = 0.60        # seconds of ramp after it
SCORE_GAIN = 1.00


# ---------------------------------------------------------------------------
# Getting the takes in
# ---------------------------------------------------------------------------


def ffmpeg_exe() -> str:
    try:
        sys.path.insert(0, os.path.join(HERE, os.pardir))
        from engine.ffmpeg import ffmpeg_path  # type: ignore
        return ffmpeg_path()
    except Exception:
        pass
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    import shutil
    exe = shutil.which("ffmpeg")
    if not exe:
        raise RuntimeError("no ffmpeg available")
    return exe


def read_wav_mono(path: str) -> np.ndarray:
    with wave.open(path) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
        a = a.astype(np.float32) / 32768.0
        if w.getnchannels() == 2:
            a = a.reshape(-1, 2).mean(1)
    return a


def take(name: str) -> np.ndarray:
    """Decode, trim and level one narration take. Cached as .npy."""
    os.makedirs(CACHE, exist_ok=True)
    npy = os.path.join(CACHE, name + ".npy")
    if os.path.exists(npy):
        return np.load(npy)

    src = os.path.join(AUDIO, "vo_%s.mp3" % name)
    if not os.path.exists(src):
        raise FileNotFoundError(src)
    tmp = os.path.join(CACHE, name + ".wav")
    subprocess.run([ffmpeg_exe(), "-y", "-loglevel", "error", "-i", src,
                    "-ac", "1", "-ar", str(SR), tmp], check=True)
    a = read_wav_mono(tmp)
    os.remove(tmp)

    # trim the silence either side, leaving a little air
    idx = np.where(np.abs(a) > 0.010)[0]
    if len(idx):
        a = a[max(0, idx[0] - int(0.05 * SR)): idx[-1] + int(0.14 * SR)]
    a = voice_chain(a)
    r = float(np.sqrt(np.mean(a ** 2)))
    if r > 1e-6:
        a = a * (VOICE_RMS / r)
    if np.abs(a).max() > 0.95:
        a = a * (0.95 / np.abs(a).max())
    # never let a take click out
    tail = min(int(0.09 * SR), len(a))
    if tail > 10:
        a[-tail:] *= np.linspace(1.0, 0.0, tail)
    a = a.astype(np.float32)
    np.save(npy, a)
    return a


def voice_chain(a: np.ndarray) -> np.ndarray:
    """1965 magnetic narration: warm, close, and steady."""
    n = len(a)
    S = np.fft.rfft(a)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    S *= np.clip((f - 55.0) / 70.0, 0, 1) ** 2            # roll off the rumble
    S *= np.clip((9000.0 - f) / 3200.0, 0, 1) ** 1.1      # magnetic, not optical
    S *= 1 + 0.42 * np.exp(-((f - 300.0) / 200.0) ** 2)   # ribbon chest
    S *= 1 + 0.60 * np.exp(-((f - 2200.0) / 1300.0) ** 2) # presence, for words
    S *= 1 - 0.30 * np.exp(-((f - 760.0) / 260.0) ** 2)   # take out the honk
    a = np.fft.irfft(S, n).astype(np.float32)

    # a steadier transport than optical: a trace of wow, no flutter
    t = np.arange(n) / SR
    wow = 1.0 + 0.0007 * np.sin(2 * np.pi * 0.43 * t)
    a = a[np.clip((np.arange(n) * wow).astype(np.int64), 0, n - 1)]

    # the levelling amplifier in the booth
    env = np.abs(a)
    k = max(1, int(0.020 * SR))
    env = np.convolve(env, np.ones(k) / k, mode="same")
    env = np.maximum(env, 1e-4)
    gain = np.clip((float(np.percentile(env, 72)) / env) ** 0.50, 0.75, 2.8)
    k2 = max(1, int(0.012 * SR))
    gain = np.convolve(gain, np.ones(k2) / k2, mode="same")
    a = a * gain

    # a small booth, two reflections, nothing more
    for d, g in ((int(0.019 * SR), 0.085), (int(0.041 * SR), 0.045)):
        e = np.zeros_like(a)
        e[d:] = a[:-d] * g
        a = a + e
    return a.astype(np.float32)


# ---------------------------------------------------------------------------
# The marriage
# ---------------------------------------------------------------------------


def duck_curve(n: int, spans: list[tuple[float, float]]) -> np.ndarray:
    """One trapezoid per take: the score steps back for a paragraph, not a word."""
    g = np.ones(n, dtype=np.float32)
    for t0, t1 in spans:
        a = int(max(0.0, t0 - DUCK_IN) * SR)
        b = int(min(n / SR, t1 + DUCK_OUT) * SR)
        if b <= a:
            continue
        seg = np.full(b - a, DUCK_TO, dtype=np.float32)
        ramp_in = min(int(DUCK_IN * SR), len(seg) // 2)
        ramp_out = min(int(DUCK_OUT * SR), len(seg) // 2)
        if ramp_in:
            seg[:ramp_in] = np.linspace(1.0, DUCK_TO, ramp_in)
        if ramp_out:
            seg[-ramp_out:] = np.linspace(DUCK_TO, 1.0, ramp_out)
        g[a:b] = np.minimum(g[a:b], seg)
    return g


def build(verbose: bool = True) -> str:
    total = total_duration()
    n = int(round(total * SR))

    # ---- the voice, laid against the clock ----
    voice = np.zeros(n, dtype=np.float32)
    spans: list[tuple[float, float]] = []
    rows = []
    for name in sorted(VO_AT, key=lambda k: VO_AT[k]):
        v = take(name)
        i0 = int(round(VO_AT[name] * SR))
        v = v[: max(0, n - i0)]
        voice[i0:i0 + len(v)] += v
        t0, t1 = VO_AT[name], VO_AT[name] + len(v) / SR
        spans.append((t0, t1))
        rows.append((name, t0, t1, len(v) / SR,
                     float(np.sqrt(np.mean(v ** 2))), float(np.abs(v).max())))

    if verbose:
        print("narration")
        print("  take    in      out     len    rms   peak  words")
        for name, t0, t1, d, r, pk in rows:
            words = len(NARRATION[name].split())
            print("  %-4s %7.2f %7.2f %6.2f  %.3f  %.2f  %3d"
                  % (name, t0, t1, d, r, pk, words))
        over = [r[0] for r in rows if r[2] > total]
        print("  takes running past the end:", over or "none")

    # ---- the score, ducked ----
    score = cornmusic.build(total)
    if len(score) < n:
        score = np.pad(score, (0, n - len(score)))
    score = score[:n].astype(np.float32)
    duck = duck_curve(n, spans)
    score = score * duck * SCORE_GAIN

    # ---- mono at heart: dry dead centre, the tank spread ----
    dry = score + voice
    tank = cs.spring_reverb(dry, mix=1.0) - dry       # the tank's return alone
    d = int(0.011 * SR)                               # the two sides of the tank
    tl = tank
    tr = np.concatenate([np.zeros(d, np.float32), tank[:-d]])
    left = dry + tl * 0.13
    right = dry + tr * 0.13

    mix = np.stack([left, right], axis=1)
    # the dubbing theatre: a hair of bus squash, then up to just under full scale
    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    pk = float(np.abs(mix).max())
    if pk > 0:
        mix *= 0.985 / pk

    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, "soundtrack.wav")
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())

    if verbose:
        mono = mix.mean(1)
        spoken = duck < 0.999
        print()
        print("mix")
        print("  %.2f s, %d takes, voice over %.0f%% of the film"
              % (total, len(rows), 100.0 * spoken.mean()))
        print("  peak %.3f  rms %.4f  mono-fold rms %.4f"
              % (float(np.abs(mix).max()), float(np.sqrt((mix ** 2).mean())),
                 float(np.sqrt((mono ** 2).mean()))))
        vr = float(np.sqrt(np.mean(voice[spoken] ** 2)))
        sr_ = float(np.sqrt(np.mean(score[spoken] ** 2)))
        print("  under narration: voice %.4f, score %.4f  (%+.1f dB apart)"
              % (vr, sr_, 20 * np.log10(max(vr, 1e-9) / max(sr_, 1e-9))))
        print("  wrote", out)
    return out


if __name__ == "__main__":
    build()
