"""THE WAR OF THE WORLDS — the soundtrack: the synthesised score plus the narration.

The narration is spoken by a registered voice, converted to WAV, trimmed,
then passed through a 1978 chain: a band-pass for the optical-track bandwidth,
a whisper of wow, a little room, and a hiss bed. It sits under the score.

    python make_audio.py            # -> out/soundtrack.wav
"""

from __future__ import annotations

import os
import subprocess
import wave

import numpy as np

import imageio_ffmpeg
import score
from shots import voice_beds

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
VOICE = os.path.join(OUT, "voice")
SR = score.SR


def read_wav_mono(path: str) -> np.ndarray:
    with wave.open(path) as w:
        n = w.getnframes()
        a = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float32) / 32768.0
        if w.getnchannels() == 2:
            a = a.reshape(-1, 2).mean(1)
    return a


def to_wav(src_mp3: str, dst_wav: str):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", src_mp3,
                    "-ac", "1", "-ar", str(SR), dst_wav], check=True)


def prep_takes():
    """Normalise every take: trim the silence, even out the level, report length."""
    clips = {}
    os.makedirs(os.path.join(OUT, "voice16"), exist_ok=True)
    for i in range(1, 11):
        wav = os.path.join(OUT, "voice16", f"v{i:02d}.wav")
        src = os.path.join(VOICE, f"v{i:02d}.mp3")
        if not os.path.exists(wav) and os.path.exists(src):
            to_wav(src, wav)
        if not os.path.exists(wav):
            continue
        a = read_wav_mono(wav)
        idx = np.where(np.abs(a) > 0.012)[0]
        if len(idx) == 0:
            continue
        a = a[max(0, idx[0] - int(0.06 * SR)): idx[-1] + int(0.12 * SR)]
        # gentle levelling: peak-normalise, then a soft compressor
        a = a / max(1e-6, np.abs(a).max())
        a = np.tanh(a * 1.35) / np.tanh(1.35)
        # lift each take to a common loudness so the narration does not wander
        r = np.sqrt(np.mean(a ** 2))
        if r > 1e-5:
            a = a * (0.24 / r)
            if np.abs(a).max() > 0.95:
                a = a * (0.95 / np.abs(a).max())
        peak = float(np.abs(a).max())
        clips[f"v{i:02d}"] = (len(a) / SR, peak)
        np.save(wav.replace(".wav", ".npy"), a.astype(np.float32))
    return clips


def radio_chain(a: np.ndarray) -> np.ndarray:
    """A 1974 optical-track voice: narrow, warm, and audible over a score.

    Band-limit first, then compress *after* filtering — otherwise the mix loses
    exactly the consonants that carry the words.
    """
    n = len(a)
    S = np.fft.rfft(a)
    f = np.fft.rfftfreq(n, 1 / SR)
    lo = np.clip((f - 70) / 80, 0, 1) ** 2
    hi = np.clip((7000 - f) / 2800, 0, 1) ** 1.3
    S = S * lo * hi
    S = S * (1 + 0.85 * np.exp(-((f - 2400) / 1400) ** 2))   # presence
    S = S * (1 + 0.35 * np.exp(-((f - 380) / 220) ** 2))     # chest
    a = np.fft.irfft(S, n)
    # tape wow
    t = np.arange(n) / SR
    wow = 1.0 + 0.0016 * np.sin(2 * np.pi * 0.7 * t)
    a = a[np.clip((np.arange(n) * wow).astype(np.int64), 0, n - 1)]
    # a soft compressor: lift the quiet parts of a quiet take
    env = np.abs(a)
    k = max(1, int(0.02 * SR))
    env = np.convolve(env, np.ones(k) / k, mode="same")
    env = np.maximum(env, 1e-4)
    target = np.percentile(env, 75)
    gain = np.clip((target / env) ** 0.55, 0.7, 3.2)
    k2 = max(1, int(0.01 * SR))
    gain = np.convolve(gain, np.ones(k2) / k2, mode="same")
    a = a * gain
    # a small wooden room
    for d, g in ((int(0.031 * SR), 0.11), (int(0.067 * SR), 0.06)):
        e = np.zeros_like(a)
        e[d:] = a[:-d] * g
        a = a + e
    return a


def level_bed(sc: np.ndarray, target_rms: float = 0.050) -> np.ndarray:
    """Slow upward-only AGC so a sparse pad does not sit 15 dB under the rest.

    Only quiet passages are lifted, and never more than 3x: the score keeps its
    shape, but a listener does not have to touch the volume between shots.
    """
    mono = sc.mean(1)
    n = len(mono)
    win = int(0.5 * SR)
    k = np.ones(win) / win
    env = np.sqrt(np.convolve(mono.astype(np.float64) ** 2, k, mode="same") + 1e-12)
    ref = float(np.percentile(env, 65)) or 1e-6
    gain = np.clip((ref / np.maximum(env, 1e-6)) ** 0.8, 1.0, 3.0)
    # smooth the gain so it never pumps
    gk = np.ones(int(1.2 * SR)) / int(1.2 * SR)
    gain = np.convolve(gain, gk, mode="same")
    out = sc * gain[:, None]
    r = float(np.sqrt((out ** 2).mean()))
    if r > 1e-6:
        out *= target_rms / r
    return out


def build_soundtrack(score_gain: float = 1.0) -> str:
    clips = prep_takes()
    beds = voice_beds(clips)
    n_total = int(score.DURATION * SR)
    print("voice beds:")
    for (a, b, wav) in beds:
        print(f"  {wav}  {a:6.2f} -> {b:6.2f}  ({b - a:4.2f}s)")

    # the score, levelled then ducked under the narration
    score_path = os.path.join(OUT, "score.wav")
    score.write(score_path, score.DURATION, beds)
    with wave.open(score_path) as w:
        sc = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768
        sc = sc.reshape(-1, 2)

    sc = level_bed(sc)
    voice = np.zeros((n_total, 2), dtype=np.float32)
    for (a, b, wav) in beds:
        p = os.path.join(OUT, "voice16", wav + ".npy")
        v = np.load(p)
        v = radio_chain(v)
        # one loudness for every take, so the voice does not wander take to take
        r = float(np.sqrt(np.mean(v ** 2)))
        if r > 1e-6:
            v = v * (0.085 / r)
        if np.abs(v).max() > 0.95:
            v = v * (0.95 / np.abs(v).max())
        i0 = int(a * SR)
        v = v[: max(0, n_total - i0)]
        # narration is dead centre, with the tiniest spread for air
        voice[i0:i0 + len(v), 0] += v * 1.0
        voice[i0:i0 + len(v), 1] += v * 0.97
        # fade the tail so a take never clicks out
        tail = min(int(0.08 * SR), len(v))
        if tail > 10:
            voice[i0 + len(v) - tail:i0 + len(v)] *= np.linspace(1, 0, tail)[:, None]

    # the scene ambience sits back under the narration; the carrier must not
    BED = score_gain
    mix = sc * BED + voice * 1.0
    # a hair of bus compression, then a soft limit
    peak = float(np.max(np.abs(mix)))
    if peak > 1.0:
        mix = np.tanh(mix / peak * 1.05) / np.tanh(1.05) * 0.95
    # loudness, honestly: hold the bed where it was placed and lift the mix to
    # just under full scale, so the narration is not 4 dB under the ambience
    bed_rms = float(np.sqrt((sc ** 2).mean())) * BED
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= min(1.30, 0.985 / peak)
    out = os.path.join(OUT, "soundtrack.wav")
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes())
    print("wrote", out, f"{mix.shape[0] / SR:.2f}s")
    return out


if __name__ == "__main__":
    build_soundtrack()
