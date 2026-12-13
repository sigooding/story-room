"""PORCHLIGHT — the soundtrack: the synthesised score plus the narration.

The narration is spoken by a registered voice, converted to WAV, trimmed,
then passed through a 1974 chain: a band-pass for the optical-track bandwidth,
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
from shots_ph import voice_beds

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
        peak = float(np.abs(a).max())
        clips[f"v{i:02d}"] = (len(a) / SR, peak)
        np.save(wav.replace(".wav", ".npy"), a.astype(np.float32))
    return clips


def radio_chain(a: np.ndarray) -> np.ndarray:
    """A 1974 optical-track voice: narrow, warm, slightly worn."""
    n = len(a)
    S = np.fft.rfft(a)
    f = np.fft.rfftfreq(n, 1 / SR)
    # band-limit: rolling off below 110 Hz and above 5.6 kHz
    lo = np.clip((f - 70) / 90, 0, 1) ** 2
    hi = np.clip((6000 - f) / 2600, 0, 1) ** 1.4
    S = S * lo * hi
    # a presence lift so it reads against the score
    S = S * (1 + 0.55 * np.exp(-((f - 2100) / 1200) ** 2))
    a = np.fft.irfft(S, n)
    # tape wow
    t = np.arange(n) / SR
    wow = 1.0 + 0.0018 * np.sin(2 * np.pi * 0.7 * t)
    a = a[np.clip((np.arange(n) * wow).astype(np.int64), 0, n - 1)]
    # a small wooden room, and a touch of print-through
    for d, g in ((int(0.031 * SR), 0.10), (int(0.067 * SR), 0.06)):
        e = np.zeros_like(a)
        e[d:] = a[:-d] * g
        a = a + e
    a = a / max(1e-6, np.abs(a).max())
    return a * 0.88


def build_soundtrack() -> str:
    clips = prep_takes()
    beds = voice_beds(clips)
    n_total = int(score.DURATION * SR)
    print("voice beds:")
    for (a, b, wav) in beds:
        print(f"  {wav}  {a:6.2f} -> {b:6.2f}  ({b - a:4.2f}s)")

    # the score, ducked under the narration
    score_path = os.path.join(OUT, "score.wav")
    score.write(score_path, score.DURATION, beds)
    with wave.open(score_path) as w:
        sc = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768
        sc = sc.reshape(-1, 2)

    voice = np.zeros(n_total, dtype=np.float32) if False else np.zeros((n_total, 2), dtype=np.float32)
    for (a, b, wav) in beds:
        p = os.path.join(OUT, "voice16", wav + ".npy")
        v = np.load(p)
        v = radio_chain(v)
        i0 = int(a * SR)
        v = v[: max(0, n_total - i0)]
        # narration is dead centre, with the tiniest spread for air
        voice[i0:i0 + len(v), 0] += v * 1.0
        voice[i0:i0 + len(v), 1] += v * 0.97
        # fade the tail so a take never clicks out
        tail = min(int(0.08 * SR), len(v))
        if tail > 10:
            voice[i0 + len(v) - tail:i0 + len(v)] *= np.linspace(1, 0, tail)[:, None]

    mix = sc * 0.86 + voice * 1.0
    # a hair of bus compression, then a soft limit
    peak = float(np.max(np.abs(mix)))
    if peak > 1.0:
        mix = np.tanh(mix / peak * 1.05) / np.tanh(1.05) * 0.95
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.89 / peak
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
