"""NUMBER FOUR WITH A BULLET — the score, arranged against the cut.

The film is 169.5 s. The music has to do one specific job: the corn must
sound like four voices arriving one at a time, and when the combine comes
it must stop sounding like four voices.

Everything here is synthesised by cornscore. No samples, no credits.
"""

from __future__ import annotations

import math

import numpy as np

import cornscore as cs
from cornscore import (SR, BEAT, CHORDS, Mix, am_radio, bari_guitar, choir, farfisa,
                       handclap, hz, kick, normalise, snare, spring_reverb, strings,
                       tambourine, upright, vibraphone, voice)

BAR = 4 * BEAT                      # 2.034 s
TURN = ["G", "Em", "C", "D"]        # I - vi - IV - V, 1965's workhorse


def _bars(t0: float, n: int):
    """(start time, chord name) for n bars of the turnaround from t0."""
    return [(t0 + i * BAR, TURN[i % len(TURN)]) for i in range(n)]


# ---------------------------------------------------------------------------
# Section builders
# ---------------------------------------------------------------------------


def title_cue(m: Mix, t0: float, dur: float) -> None:
    """A single voice gives the note; the other three find it; a bullet lands."""
    m.add(t0 + 0.4, voice(hz("G3"), 3.4, "oo", amp=0.17, attack=0.7, release=1.1, seed=1))
    m.add(t0 + 1.6, vibraphone(hz("G4"), 2.6, amp=0.11))
    # the four arrive under the title
    m.add(t0 + 2.6, choir("G", 4.2, "oo", amp=0.105, stagger=0.42, seed=3))
    # the bullet: an organ stab and a clap, on the beat the dot punches in
    m.add(t0 + 3.1, farfisa(hz("G3"), 0.5, amp=0.17))
    m.add(t0 + 3.1, handclap(amp=0.2, seed=1))
    m.add(t0 + 3.12, upright(hz("G1"), 0.7, amp=0.3))
    # settle
    m.add(t0 + 5.6, choir("C", 3.0, "oo", amp=0.085, stagger=0.3, seed=5))
    m.add(t0 + 7.4, strings(hz("D4"), 3.4, amp=0.07))
    m.add(t0 + 7.4, upright(hz("D2"), 1.6, amp=0.22))


def night(m: Mix, t0: float, dur: float) -> None:
    """s01-s04. A road, a dead engine, nothing coming. Pulse and air."""
    for i, (bt, ch) in enumerate(_bars(t0, int(dur / BAR) + 1)):
        if bt > t0 + dur:
            break
        root = CHORDS[ch][0]
        m.add(bt, upright(hz(root), 1.1, amp=0.20))
        m.add(bt + 2 * BEAT, upright(hz(root), 0.8, amp=0.13))
        if i % 2 == 0:
            m.add(bt + BEAT * 1.5, vibraphone(hz(CHORDS[ch][2]), 2.0, amp=0.055))
        m.add(bt, strings(hz(CHORDS[ch][1]), BAR * 1.1, amp=0.035))


def waking(m: Mix, t0: float, dur: float) -> None:
    """s05-s06. Not a breath of wind, and all of it moving. One voice leaks in."""
    m.add(t0, strings(hz("G2"), dur, amp=0.055))
    m.add(t0, strings(hz("D3"), dur, amp=0.040))
    for i, (bt, ch) in enumerate(_bars(t0, int(dur / BAR) + 1)):
        if bt > t0 + dur - 0.5:
            break
        m.add(bt, upright(hz(CHORDS[ch][0]), 1.2, amp=0.16))
    # the first voice, almost not there
    m.add(t0 + dur - 5.6, voice(hz("G3"), 5.0, "oo", amp=0.075,
                                attack=1.9, release=1.6, breath=0.09, seed=11))


def the_four(m: Mix, t0: float, dur: float) -> None:
    """s07-s10. The field sings. Parts enter bottom-up, a beat apart, as the
    rings spread on screen. This is the centre of the film."""
    # entry: bass, tenor, alto, soprano, each a bar later
    entries = [("G2", 0.0), ("B3", 1.0), ("D4", 2.0), ("G4", 3.0)]
    for i, (nm, b) in enumerate(entries):
        m.add(t0 + b * BAR,
              voice(hz(nm), 9.0 - b * 0.7, "oo", amp=0.105,
                    attack=0.9, release=1.8, breath=0.045 + 0.01 * i, seed=20 + i))
    # then they hold the changes together
    t = t0 + 9.2
    for bt, ch in _bars(t, int(max(0.0, dur - 9.2) / BAR) + 1):
        if bt > t0 + dur - 1.0:
            break
        m.add(bt, choir(ch, BAR * 1.12, "oo", amp=0.085, stagger=0.0, seed=30 + int(bt)))
        m.add(bt, upright(hz(CHORDS[ch][0]), 1.2, amp=0.15))
    # the Carlsen Brothers jingle, four-square and cheerful, buried in it
    m.add(t0 + 9.6, farfisa(hz("G4"), 0.42, amp=0.085))
    m.add(t0 + 10.1, farfisa(hz("E4"), 0.42, amp=0.085))
    m.add(t0 + 10.6, farfisa(hz("C4"), 0.42, amp=0.085))
    m.add(t0 + 11.1, farfisa(hz("D4"), 0.8, amp=0.085))


def taking_charge(m: Mix, t0: float, dur: float) -> None:
    """s11-s12. Darlene raises a hand and the field becomes a group."""
    for i, (bt, ch) in enumerate(_bars(t0, int(dur / BAR) + 1)):
        if bt > t0 + dur - 0.3:
            break
        root = CHORDS[ch][0]
        m.add(bt, upright(hz(root), 0.95, amp=0.24))
        m.add(bt + 2 * BEAT, upright(hz(root), 0.8, amp=0.19))
        m.add(bt + BEAT, tambourine(amp=0.11, seed=i))
        m.add(bt + 3 * BEAT, tambourine(amp=0.11, seed=i + 40))
        m.add(bt, farfisa(hz(CHORDS[ch][2]), BAR * 0.85, amp=0.10))
        m.add(bt + 2 * BEAT, bari_guitar(hz(CHORDS[ch][1]), 1.1, amp=0.12))
        m.add(bt, choir(ch, BAR * 1.05, "oo", amp=0.075, seed=50 + i))


def the_hit(m: Mix, t0: float, dur: float, radio: float = 0.0,
            thin: bool = False, gain: float = 1.0) -> None:
    """The record itself. radio>0 squeezes it through a speaker, gain sets
    how loud that speaker is in the room."""
    sub = Mix(dur + 3.0)
    for i, (bt, ch) in enumerate(_bars(0.0, int(dur / BAR) + 1)):
        if bt > dur - 0.3:
            break
        root, third, fifth, top = CHORDS[ch]
        sub.add(bt, upright(hz(root), 0.9, amp=0.26))
        sub.add(bt + 1.5 * BEAT, upright(hz(root), 0.5, amp=0.15))
        sub.add(bt + 2 * BEAT, upright(hz(fifth), 0.8, amp=0.20))
        sub.add(bt, kick(amp=0.30))
        sub.add(bt + 2 * BEAT, kick(amp=0.26))
        sub.add(bt + BEAT, snare(amp=0.20, seed=i))
        sub.add(bt + 3 * BEAT, snare(amp=0.20, seed=i + 7))
        sub.add(bt + BEAT, handclap(amp=0.16, seed=i))
        sub.add(bt + 3 * BEAT, handclap(amp=0.16, seed=i + 9))
        for k in range(4):
            sub.add(bt + k * BEAT, tambourine(amp=0.075, seed=i * 4 + k))
        sub.add(bt, farfisa(hz(third), BAR * 0.9, amp=0.115))
        sub.add(bt + 0.5 * BEAT, bari_guitar(hz(root), 1.3, amp=0.13))
        sub.add(bt + 2.5 * BEAT, bari_guitar(hz(fifth), 1.0, amp=0.10))
        if not thin:
            sub.add(bt, strings(hz(top), BAR * 1.1, amp=0.050))
        sub.add(bt, choir(ch, BAR * 1.05, "oo",
                          amp=0.070 if thin else 0.090, seed=70 + i))
    x = sub.out(dur)
    x = spring_reverb(x, mix=0.14)
    if radio > 0:
        x = am_radio(x, drive=1.3 + radio) * (0.85 + 0.15 * radio)
    m.add(t0, x * gain)


def the_combine(m: Mix, t0: float, dur: float) -> None:
    """s21-s22. Not a villain. A combine.

    The parts stop one at a time as the machine reaches them: the bass goes
    first and the top voice is left alone in an empty field, which is the
    worst way round for everyone except the audience.
    """
    # a low diesel bed that swallows the key
    t = np.linspace(0, dur, int(dur * SR), endpoint=False, dtype=np.float32)
    rumble = (np.sin(2 * math.pi * 41.0 * t) * 0.5
              + np.sin(2 * math.pi * 62.5 * t + 1.1) * 0.3
              + np.sin(2 * math.pi * 27.0 * t + 0.4) * 0.35)
    rng = np.random.default_rng(99)
    chaff = cs._onepole_lp(rng.standard_normal(len(t)).astype(np.float32), 900.0)
    swell = np.clip(np.linspace(0.25, 1.0, len(t)) ** 1.5, 0, 1)
    m.add(t0, (rumble * 0.11 + chaff * 0.05) * swell)

    # cut off in turn -- index 0 (top) holds longest, the bass stops first
    for i, nm in enumerate(["G4", "D4", "B3", "G2"]):
        length = max(0.9, dur * 0.62 - i * dur * 0.135)
        v = voice(hz(nm), length, "oo", amp=0.085, attack=0.5,
                  release=0.18, breath=0.05, seed=90 + i)
        # each one is simply stopped, not faded out
        cut = int(len(v) * 0.985)
        v[cut:] = np.linspace(v[cut] if cut < len(v) else 0.0, 0.0, len(v) - cut)
        m.add(t0 + 0.3, v)
    # one flat, wrong interval left hanging
    m.add(t0 + dur * 0.70, voice(hz("Ab3"), 2.2, "oh", amp=0.055,
                                 attack=0.3, release=1.3, seed=95))


def spring_cue(m: Mix, t0: float, dur: float) -> None:
    """s23-s24. New corn, four inches high. She gives them the note again."""
    m.add(t0 + 0.6, vibraphone(hz("G4"), 3.0, amp=0.10))
    m.add(t0 + 1.2, voice(hz("G3"), 4.6, "oo", amp=0.11,
                          attack=1.1, release=1.6, seed=101))
    m.add(t0 + 4.4, choir("G", 5.2, "oo", amp=0.080, stagger=0.55, seed=103))
    for bt, ch in _bars(t0 + 5.0, int(max(0.0, dur - 5.0) / BAR) + 1):
        if bt > t0 + dur - 0.6:
            break
        m.add(bt, upright(hz(CHORDS[ch][0]), 1.1, amp=0.15))
        m.add(bt, strings(hz(CHORDS[ch][2]), BAR * 1.1, amp=0.045))
    # she raises her hand and gives them the note; it comes back
    m.add(t0 + dur - 7.4, voice(hz("D4"), 2.0, "oo", amp=0.085,
                                attack=0.5, release=1.0, seed=105))
    m.add(t0 + dur - 5.0, choir("G", 4.4, "oo", amp=0.090,
                                stagger=0.30, seed=107))


def end_cue(m: Mix, t0: float, dur: float) -> None:
    """The theme, whole, warm, and then gone."""
    for i, (bt, ch) in enumerate(_bars(t0, int(dur / BAR) + 1)):
        if bt > t0 + dur - 1.2:
            break
        root, third, fifth, top = CHORDS[ch]
        m.add(bt, upright(hz(root), 1.0, amp=0.20))
        m.add(bt + 2 * BEAT, upright(hz(fifth), 0.8, amp=0.15))
        m.add(bt + BEAT, tambourine(amp=0.07, seed=200 + i))
        m.add(bt + 3 * BEAT, tambourine(amp=0.07, seed=210 + i))
        m.add(bt, farfisa(hz(third), BAR * 0.9, amp=0.085))
        m.add(bt, choir(ch, BAR * 1.08, "oo", amp=0.080, seed=120 + i))
        m.add(bt, strings(hz(top), BAR * 1.1, amp=0.045))
    # last chord, held, four voices, no band
    last = t0 + dur - 5.2
    m.add(last, choir("G", 4.6, "oo", amp=0.095, stagger=0.18, seed=140))
    m.add(last, upright(hz("G1"), 2.2, amp=0.18))


# ---------------------------------------------------------------------------
# The whole score
# ---------------------------------------------------------------------------


# Cue times are the conformed cut's, shot for shot. The record is one piece of
# music heard through three progressively worse speakers: an acetate in a Cedar
# Rapids office, a jukebox, and the speaker of a television set. That is the
# joke, so it has to be the same arrangement each time, only dirtier.

CUES = [
    ("title",        title_cue,      0.0,  11.0),   # title card
    ("night",        night,         11.0,  38.0),   # s01-s04
    ("waking",       waking,        49.0,  17.0),   # s05-s06
    ("the four",     the_four,      66.0,  24.0),   # s07-s09
    ("taking charge", taking_charge, 90.0, 26.0),   # s10-s12
    ("the hit",      the_hit,      116.0,  17.4),   # s13-s16, the office
    ("jukebox",      the_hit,      133.4,  17.0),   # s17-s18
    ("television",   the_hit,      150.4,  13.5),   # s19-s20
    ("combine",      the_combine,  163.9,  18.5),   # s21-s22
    ("spring",       spring_cue,   182.4,  21.5),   # s23-s24
    ("end",          end_cue,      203.9,  12.0),   # end card
]

# how each playback of the record is soiled, and how loud that speaker is
SPEAKER = {
    "jukebox":    dict(radio=0.55, gain=0.80),
    "television": dict(radio=0.95, thin=True, gain=0.52),
}


def build(total: float = 215.9, verbose: bool = False) -> np.ndarray:
    m = Mix(total + 4.0)
    for name, fn, t0, dur in CUES:
        if verbose:
            print("  %-14s %6.1f +%5.1f" % (name, t0, dur))
        fn(m, t0, dur, **SPEAKER.get(name, {}))

    x = m.out(total)
    x = spring_reverb(x, mix=0.10)
    # a gentle bus squash, the way a 1965 mix bus behaved
    x = np.tanh(x * 1.25) * 0.8
    return normalise(x, 0.86)


if __name__ == "__main__":
    import time
    t0 = time.time()
    print("building score...")
    x = build(verbose=True)
    print("%.1f s of audio in %.1f s wall" % (len(x) / SR, time.time() - t0))
    print("peak %.3f  rms %.4f  finite %s" % (
        float(np.abs(x).max()), float(np.sqrt((x ** 2).mean())), bool(np.isfinite(x).all())))
