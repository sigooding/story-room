"""NUMBER FOUR WITH A BULLET — the cut.

camera = ("push", z0, z1, ax, ay)      slow dolly in
         ("pull", z0, z1, ax, ay)      slow dolly out
         ("pan",  z, ax0, ay0, ax1, ay1)
         ("static", z, ax, ay)
         ("drift", z, ax, ay, amp)     a hand on the rostrum, breathing

ax/ay are the framing centre as fractions of the plate. z is relative to
"cover". fx keys are read by shfilm.render_shot.

Narration ids point into NARRATION below; make_audio_sh.py speaks them and
lays them under the shot they belong to.
"""

from __future__ import annotations

TITLE_DUR = 11.0
END_DUR = 12.0

PLATES = {
    "road":       "art/plate_01_road.png",
    "boots":      "art/plate_02_boots.png",
    "hood":       "art/plate_03_hood.png",
    "corn":       "art/plate_04_corn_wall.png",
    "harmony":    "art/plate_05_harmony.png",
    "dash":       "art/plate_06_dash.png",
    "conducting": "art/plate_07_conducting.png",
    "station":    "art/plate_08_station.png",
    "jukebox":    "art/plate_09_jukebox.png",
    "television": "art/plate_10_television.png",
    "combine":    "art/plate_11_combine.png",
    "spring":     "art/plate_12_spring.png",
}

# Headlamp positions are per plate, in frame fractions of the *plate*, so the
# camera carries them. (x, y, radius)
LAMPS = {
    "road":       [(0.610, 0.600, 0.052), (0.690, 0.600, 0.052)],
    "boots":      [(0.395, 0.345, 0.060), (0.610, 0.345, 0.060)],
    "hood":       [(0.905, 0.640, 0.040)],
    "conducting": [(0.395, 0.760, 0.055), (0.600, 0.760, 0.055)],
    "combine":    [(0.470, 0.455, 0.040), (0.590, 0.450, 0.040)],
    "spring":     [(0.180, 0.520, 0.038), (0.235, 0.520, 0.038)],
}

MOON = {
    "road":       (0.205, 0.105, 0.065),
    "boots":      (0.845, 0.080, 0.045),
    "hood":       (0.300, 0.110, 0.050),
    "harmony":    (0.500, 0.150, 0.055),
    "conducting": (0.700, 0.300, 0.080),
    "spring":     (0.905, 0.075, 0.040),
}


SHOTS = [
    # ---- the road: eleven-forty on a Tuesday --------------------------------
    dict(id="s01", src="road", dur=9.5,
         camera=("push", 1.00, 1.05, 0.500, 0.520),
         fx=dict(lamps=1.0, moon=1.0, corn=((0.0, 0.25, 1.0, 0.95), 0.5),
                 motes=((0.25, 0.45, 0.80, 0.90), 14), bloom=0.40),
         narration="n1", fade_in=0.9),

    dict(id="s02", src="road", dur=9.0,
         camera=("push", 1.06, 1.22, 0.500, 0.470),
         fx=dict(lamps=1.05, moon=0.8, corn=((0.0, 0.25, 1.0, 0.95), 0.45),
                 bloom=0.45),
         narration="n2"),

    # ---- she gets out -------------------------------------------------------
    dict(id="s03", src="boots", dur=10.0,
         camera=("drift", 1.08, 0.500, 0.560, 0.0045),
         fx=dict(lamps=1.15, motes=((0.20, 0.30, 0.82, 0.85), 18), bloom=0.55),
         caption="Eleven-forty. Eight miles south of Shiloh."),

    dict(id="s04", src="hood", dur=9.5,
         camera=("push", 1.02, 1.16, 0.560, 0.520),
         fx=dict(lamps=0.9, moon=0.7, beam=((0.830, 0.520), 150, 34, 0.42, 0.26),
                 motes=((0.45, 0.35, 0.95, 0.80), 12), bloom=0.40),
         narration="n3"),

    # ---- the corn begins ----------------------------------------------------
    dict(id="s05", src="corn", dur=8.5,
         camera=("pan", 1.14, 0.420, 0.620, 0.560, 0.360),
         fx=dict(moon=0.55, corn=((0.0, 0.0, 1.0, 1.0), 0.9),
                 rings=dict(cx=0.50, cy=1.02, period=3.4, count=4, strength=0.10,
                            rmax=1.6, thickness=0.05, squash=0.9),
                 bloom=0.28),
         narration="n4"),

    dict(id="s06", src="corn", dur=8.5,
         camera=("push", 1.18, 1.34, 0.520, 0.430),
         fx=dict(corn=((0.0, 0.0, 1.0, 1.0), 1.35),
                 rings=dict(cx=0.50, cy=1.02, period=3.0, count=4, strength=0.17,
                            rmax=1.6, thickness=0.05, squash=0.9),
                 bloom=0.30),
         caption="Not a breath of wind, and all of it moving."),

    # ---- a hundred and sixty acres -----------------------------------------
    dict(id="s07", src="harmony", dur=9.0,
         camera=("pull", 1.22, 1.00, 0.500, 0.520),
         fx=dict(moon=0.8,
                 rings=dict(cx=0.50, cy=0.615, period=2.8, count=4, strength=0.30,
                            rmax=1.5, thickness=0.028, squash=0.40),
                 corn=((0.0, 0.52, 1.0, 1.0), 0.6), bloom=0.50),
         narration="n5"),

    dict(id="s08", src="harmony", dur=8.0,
         camera=("static", 1.04, 0.500, 0.580),
         fx=dict(rings=dict(cx=0.50, cy=0.615, period=2.2, count=4, strength=0.38,
                            rmax=1.5, thickness=0.026, squash=0.40),
                 bloom=0.55),
         caption="CARLSEN BROTHERS FEED AND SEED · FOR EVERY CREATURE ON YOUR PLACE"),

    # ---- the radio ----------------------------------------------------------
    dict(id="s09", src="dash", dur=7.0,
         camera=("push", 1.02, 1.20, 0.600, 0.560),
         fx=dict(dial=((0.560, 0.520, 0.145, 0.052), 0.50), bloom=0.35,
                 motes=((0.35, 0.25, 0.95, 0.75), 9)),
         narration="n6"),

    dict(id="s10", src="dash", dur=6.5,
         camera=("static", 1.46, 0.565, 0.540),
         fx=dict(dial=((0.560, 0.520, 0.145, 0.052), 0.62), bloom=0.40),
         caption="She turned the radio off. The singing did not stop."),

    # ---- rehearsal ----------------------------------------------------------
    dict(id="s11", src="conducting", dur=10.0,
         camera=("push", 1.00, 1.12, 0.500, 0.520),
         fx=dict(lamps=1.0, moon=0.9, corn=((0.0, 0.42, 1.0, 0.92), 0.7),
                 rings=dict(cx=0.50, cy=0.78, period=2.4, count=4, strength=0.13,
                            rmax=1.3, thickness=0.030, squash=0.42),
                 motes=((0.15, 0.40, 0.90, 0.85), 14), bloom=0.48),
         narration="n7"),

    dict(id="s12", src="conducting", dur=9.5,
         camera=("drift", 1.26, 0.495, 0.430, 0.0035),
         fx=dict(lamps=1.0, moon=0.8, corn=((0.0, 0.42, 1.0, 0.92), 0.9),
                 rings=dict(cx=0.50, cy=0.78, period=2.0, count=4, strength=0.17,
                            rmax=1.3, thickness=0.030, squash=0.42),
                 bloom=0.45),
         caption="Tenors — that is the weather. We are not doing the weather."),

    # ---- Cedar Rapids -------------------------------------------------------
    dict(id="s13", src="station", dur=4.6,
         camera=("push", 1.02, 1.12, 0.500, 0.500),
         fx=dict(daylight=((0.880, 0.420, 0.52), 0.16), bloom=0.22,
                 motes=((0.45, 0.10, 1.00, 0.85), 16)),
         caption="— Where's the group?"),

    dict(id="s14", src="station", dur=4.2,
         camera=("static", 1.34, 0.740, 0.520),
         fx=dict(daylight=((0.880, 0.420, 0.52), 0.14), bloom=0.20),
         caption="— They can't travel."),

    dict(id="s15", src="station", dur=3.8,
         camera=("static", 1.34, 0.300, 0.470),
         fx=dict(daylight=((0.880, 0.420, 0.52), 0.14), bloom=0.20),
         caption="— Everybody travels."),

    dict(id="s16", src="station", dur=4.8,
         camera=("push", 1.30, 1.44, 0.740, 0.520),
         fx=dict(daylight=((0.880, 0.420, 0.52), 0.12), bloom=0.22),
         caption="— Not everybody's planted."),

    # ---- number four --------------------------------------------------------
    dict(id="s17", src="jukebox", dur=9.0,
         camera=("push", 1.02, 1.18, 0.330, 0.520),
         fx=dict(juke=((0.255, 0.470, 0.190), 0.40), bloom=0.60,
                 motes=((0.05, 0.20, 0.60, 0.80), 10)),
         narration="n8"),

    dict(id="s18", src="jukebox", dur=8.0,
         camera=("static", 1.52, 0.270, 0.390),
         fx=dict(juke=((0.255, 0.470, 0.190), 0.52), bloom=0.70),
         narration="n9", caption="No. 4 · with a bullet · week of 13 November 1965"),

    # ---- the empty stage ----------------------------------------------------
    dict(id="s19", src="television", dur=7.5,
         camera=("push", 1.02, 1.22, 0.500, 0.480),
         fx=dict(tv=((0.355, 0.330, 0.640, 0.640), 0.42), bloom=0.40),
         narration="n10"),

    dict(id="s20", src="television", dur=6.0,
         camera=("static", 1.70, 0.500, 0.455),
         fx=dict(tv=((0.355, 0.330, 0.640, 0.640), 0.50), bloom=0.45),
         caption="THE SHILOH FOUR REGRET THAT THEY ARE UNABLE TO APPEAR"),

    # ---- October ------------------------------------------------------------
    dict(id="s21", src="combine", dur=8.5,
         camera=("push", 1.02, 1.14, 0.540, 0.520),
         fx=dict(lamps=0.75, motes=((0.30, 0.35, 0.95, 0.85), 26), bloom=0.30),
         narration="n11"),

    dict(id="s22", src="combine", dur=10.0,
         camera=("drift", 1.24, 0.300, 0.680, 0.0030),
         fx=dict(lamps=0.6, motes=((0.10, 0.40, 0.80, 0.90), 20),
                 rings=dict(cx=0.62, cy=0.70, period=4.4, count=4, strength=0.055,
                            rmax=1.2, thickness=0.040, squash=0.42),
                 bloom=0.26),
         narration="n12"),

    # ---- May ----------------------------------------------------------------
    dict(id="s23", src="spring", dur=11.0,
         camera=("pull", 1.18, 1.00, 0.430, 0.520),
         fx=dict(lamps=0.85, moon=0.5, bloom=0.42,
                 motes=((0.10, 0.30, 0.90, 0.80), 12)),
         narration="n13"),

    dict(id="s24", src="spring", dur=10.5,
         camera=("push", 1.00, 1.10, 0.330, 0.540),
         fx=dict(lamps=0.95, moon=0.5, bloom=0.50,
                 rings=dict(cx=0.33, cy=0.60, period=3.0, count=4, strength=0.10,
                            rmax=1.4, thickness=0.034, squash=0.40)),
         narration="n14", fade_out=1.2),
]


# ---------------------------------------------------------------------------
# The voice-over. One narrator, dry, Midwestern, telling it for the hundredth
# time. Ids match the `narration` keys above.
# ---------------------------------------------------------------------------

NARRATION = {
    "n1": "Darlene Pike's Dodge quit at eleven-forty on a Tuesday night in "
          "October of nineteen sixty-five, eight miles south of Shiloh, Iowa, "
          "with a hundred and sixty acres of field corn on either side of her, "
          "and nothing on the radio but a station out of Davenport.",
    "n2": "She was nineteen. She had come second in the Sweet Corn pageant three "
          "years running. Everybody agreed she had a lovely face and no ear "
          "whatsoever.",
    "n3": "She got out to look at the engine, which she could not fix. And that "
          "is when the corn began to sing.",
    "n4": "Not words. The corn did not have words. It had a hundred and sixty "
          "acres of leaves and four hundred thousand stalks, and somewhere in "
          "all of that, it had been listening to the Davenport station since the "
          "end of May.",
    "n5": "It sang her the feed-store jingle. All of it. In four parts.",
    "n6": "Their repertoire, that first night, was: one jingle for Carlsen "
          "Brothers Feed and Seed, the weather bed, eleven seconds of a Supremes "
          "record, and a long high note they had got off the test pattern.",
    "n7": "Darlene Pike could not sing. But she had sat through nine years of "
          "Mrs. Vandermeer's piano lessons, and she knew what a song was for. So "
          "she went back. Every night. Headlights on, flashlight for a baton.",
    "n8": "By the middle of September they had a song. She drove the tape to a "
          "man in Cedar Rapids, who listened to it twice, and asked where the "
          "group was.",
    "n9": "Harvest Moon Baby, by the Shiloh Four. Number four with a bullet, the "
          "second week of November. Under the Beatles, under the Supremes, and "
          "under a man singing about a boot.",
    "n10": "No photograph of the group was ever taken. Mister Sullivan's people "
           "called twice.",
    "n11": "Then it was October again. A field knows what it's for. They had "
           "known since June.",
    "n12": "They asked her not to make a fuss, in the only way they had, which "
           "was to sing the weather bed, very softly, while the combine came up "
           "the row.",
    "n13": "Corn doesn't come back. It comes up. Every spring the new crop comes "
           "up knowing nothing at all. No jingle. No Supremes. No test pattern.",
    "n14": "And every spring, Darlene Pike drives out to the Mueller place, "
           "turns the headlights on, raises her hand, and gives them the note.",
}


def timeline():
    """[(t0, t1, shot), ...] with the title card at the head."""
    out, t = [], TITLE_DUR
    for s in SHOTS:
        out.append((t, t + s["dur"], s))
        t += s["dur"]
    return out


def total_duration() -> float:
    return TITLE_DUR + sum(s["dur"] for s in SHOTS) + END_DUR


# ---------------------------------------------------------------------------
# Conformed to the recorded voice
# ---------------------------------------------------------------------------
#
# The cut above was written before the narration existed, and nine of the
# fourteen takes overran the shots they were pinned to. The voice is the one
# asset whose length is not ours to choose, so it was recorded first, measured,
# and the picture conformed to it: shot lengths hand-set for rhythm, then each
# take dropped in at an absolute time. A take is free to run across a cut —
# that is ordinary grammar and it reads better than stretching a shot to
# contain a sentence.
#
# VO_AT is authoritative for the soundtrack. `narration` on a shot says which
# line that picture is about, and is what the caption and documentation use.

VO_AT = {
    "n1":  11.80, "n2":  30.30, "n3":  41.90, "n4":  50.60,
    "n5":  66.80, "n6":  75.60, "n7":  90.80, "n8": 107.40,
    # 115.1 - 133.4 is held empty: the four-line Cedar Rapids exchange
    "n9": 134.20, "n10": 151.20, "n11": 164.70, "n12": 173.60,
    "n13": 184.00, "n14": 195.40,
}

_NARRATION_SHOT = {
    "s01": "n1", "s03": "n2", "s04": "n3", "s05": "n4", "s07": "n5",
    "s08": "n6", "s10": "n7", "s12": "n8", "s17": "n9", "s19": "n10",
    "s21": "n11", "s22": "n12", "s23": "n13", "s24": "n14",
}

for _s in SHOTS:
    _s.pop("narration", None)
    if _s["id"] in _NARRATION_SHOT:
        _s["narration"] = _NARRATION_SHOT[_s["id"]]
del _s

# two captions were sitting on shots that now carry a take
for _s in SHOTS:
    if _s["id"] == "s02":
        _s["caption"] = "Eleven-forty. Eight miles south of Shiloh."
    elif _s["id"] == "s03":
        _s.pop("caption", None)
    elif _s["id"] == "s11":
        _s["caption"] = "Tenors \u2014 that is the weather. We are not doing the weather."
    elif _s["id"] == "s12":
        _s.pop("caption", None)
del _s


if __name__ == "__main__":
    d = total_duration()
    print(f"{len(SHOTS)} shots + title + end = {d:.1f}s  ({int(d // 60)}:{d % 60:04.1f})")
    print(f"{int(round(d * 24))} frames at 24 fps")
    words = sum(len(v.split()) for v in NARRATION.values())
    chars = sum(len(v) for v in NARRATION.values())
    print(f"narration: {len(NARRATION)} takes, {words} words, {chars} characters")
