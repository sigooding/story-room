"""NINE MINUTES OF HOT — the audio cut.

Voice, a room, and a band that only plays at the beginning and the end.

The score is deliberately not wall-to-wall. It carries the opening, gets out of
the way while she tells it, and comes back underneath the confession — which is
where a 1976 picture would have put it too.

    python3 mix.py        # -> release/nine_minutes_of_hot.mp3
"""
import subprocess, wave, os
import numpy as np

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))


def load(path, sr=SR):
    tmp = "/tmp/claude-0/s/001815939808/scratchpad/_d.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path,
                    "-ac", "1", "-ar", str(sr), tmp], check=True)
    with wave.open(tmp) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    return a


def fade(a, t_in=0.0, t_out=0.0):
    a = a.copy()
    n_in, n_out = int(t_in * SR), int(t_out * SR)
    if n_in: a[:n_in] *= np.linspace(0, 1, n_in)
    if n_out: a[-n_out:] *= np.linspace(1, 0, n_out)
    return a


def tile(a, n):
    """Loop a bed to length n, crossfading the seam so it does not click."""
    xf = int(1.5 * SR)
    out = np.zeros(n, np.float32)
    pos, src = 0, a
    while pos < n:
        take = min(len(src), n - pos)
        out[pos:pos + take] += src[:take]
        if pos + take >= n:
            break
        pos += take - xf
        src = fade(a, 1.5, 1.5)
    return out[:n]


vo = load("audio/narration.mp3")
score = load("audio/score.mp3")
room = load("audio/roomtone.mp3")

LEAD = 6.0                      # water alone before she speaks
TAIL = 9.0
n = int((LEAD + len(vo) / SR + TAIL) * SR)
mix = np.zeros(n, np.float32)

# --- the voice ---------------------------------------------------------
vo = vo / max(1e-6, np.abs(vo).max()) * 0.88
i0 = int(LEAD * SR)
mix[i0:i0 + len(vo)] += vo

# --- the room: under everything, gone before the end -------------------
bed = tile(room, n) * 0.085
bed = fade(bed, 2.0, 0.0)
# the tap stops when she stands up
stop = n - int(14.0 * SR)
bed[stop:] *= np.linspace(1, 0, n - stop) ** 2
mix += bed

# --- the band: head and tail only --------------------------------------
head = fade(score[:int(52 * SR)], 3.0, 10.0) * 0.26
mix[:len(head)] += head

tail_len = int(104 * SR)
t_start = n - tail_len - int(2.0 * SR)
tail = fade(score[int(40 * SR):int(40 * SR) + tail_len], 12.0, 16.0) * 0.30
mix[t_start:t_start + len(tail)] += tail

# --- 1976 optical print: band-limit, squash, hiss -----------------------
S = np.fft.rfft(mix)
f = np.fft.rfftfreq(len(mix), 1 / SR)
S *= np.clip((f - 45) / 60, 0, 1) ** 1.5
S *= np.clip((11000 - f) / 3500, 0, 1) ** 0.9
mix = np.fft.irfft(S, len(mix)).astype(np.float32)
rng = np.random.default_rng(1976)
mix += rng.standard_normal(len(mix)).astype(np.float32) * 0.0016
mix = np.tanh(mix * 1.18) / np.tanh(1.18)
mix *= 0.97 / max(1e-6, float(np.abs(mix).max()))

out = "/tmp/claude-0/s/001815939808/scratchpad/mix.wav"
st = np.stack([mix, mix], 1)
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(st, -1, 1) * 32767).astype("<i2").tobytes())

os.makedirs("release", exist_ok=True)
dst = "release/nine_minutes_of_hot.mp3"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out,
                "-codec:a", "libmp3lame", "-b:a", "256k", dst], check=True)
print("voice  %6.1f s" % (len(vo) / SR))
print("total  %6.1f s  (%d:%02d)" % (n / SR, n // SR // 60, n // SR % 60))
print("peak %.3f  rms %.4f  finite %s"
      % (float(np.abs(mix).max()), float(np.sqrt((mix ** 2).mean())),
         bool(np.isfinite(mix).all())))
print("wrote", dst)
