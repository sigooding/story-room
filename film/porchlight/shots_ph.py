"""PORCHLIGHT — the cut.

Camera: ("push", z0, z1, ax, ay) | ("pull", z0, z1, ax, ay)
        ("pan", z, ax0, ay0, ax1, ay1) | ("static", z, ax, ay)
        ("hand", z, ax, ay, amp)  -- a nervous handheld drift, like a 16mm Bolex

ax/ay are the framing centre in frame fractions. z is relative to 'cover'.
Narration is the woman's voice-over; it is timed in ``atmos_cues`` below.
"""

from __future__ import annotations

from plstyle import ease

TITLE_DUR = 9.5
END_DUR = 12.0

# every plate and what it is
PLATES = {
    "window":   "art/plate_01_window.png",      # three panes, room above and below
    "porch":    "art/plate_02_porch_rain.png",
    "door":     "art/plate_03_door.png",        # drawn as a plate; was a crop of a still
    "kitchen":  "art/plate_03_kitchen.png",
    "mother":   "art/plate_04_mother.png",
    "barn":     "art/plate_05_barn.png",
    "tower":    "art/plate_06_tower.png",
    "listener": "art/plate_07_listener.png",
    "porches":  "art/plate_08_porches.png",
    "dawn":     "art/plate_09_dawn.png",
    "courthouse": "art/plate_10_courthouse.png",
}

SHOTS = [
    # ---- cold open: the window ------------------------------------------
    dict(id="s01", src="window", dur=8.0,
         camera=("push", 1.00, 1.02, 0.53, 0.46),
         fx=dict(sweep=(0.0, 0.95, 15.0, 0.30, -0.6),
                 rotors=[(0.638, 0.245, 0.060), (0.688, 0.303, 0.038)],
                 glare=(0.34, 0.10, 0.80, 0.90),
                 motes=(0.05, 0.10, 0.95, 0.90)),
         caption=None, narration="n1", fade_in=0.55),

    dict(id="s02", src="window", dur=4.5,
         camera=("push", 1.02, 1.20, 0.63, 0.32),
         fx=dict(sweep=(0.0, 0.95, 15.0, 0.30, -0.6),
                 rotors=[(0.638, 0.245, 0.060), (0.688, 0.303, 0.038)],
                 glare=(0.34, 0.10, 0.80, 0.90)),
         caption=None, narration="n2"),

    # ---- the porch: the rule --------------------------------------------
    dict(id="s03", src="porch", dur=6.5,
         camera=("push", 1.01, 1.06, 0.50, 0.52),
         fx=dict(rain=1.0, rain_region=(0.20, 0.0, 0.86, 0.80), bulb=(0.50, 0.20, 0.10, "spill"),
                 puddle=(0.34, 0.80, 0.70, 0.99, 0.7), motes=(0.30, 0.10, 0.75, 0.75)),
         caption="A light on the porch meant the house was clean.", narration=None),

    dict(id="s04", src="porch", dur=5.0,
         camera=("pull", 1.06, 1.0, 0.50, 0.46),
         fx=dict(rain=0.8, rain_region=(0.20, 0.0, 0.86, 0.80), bulb=(0.50, 0.20, 0.10, "spill"),
                 puddle=(0.34, 0.80, 0.70, 0.99, 0.6)),
         caption="Eli kept the list. Nine porches and a radio.", narration=None),

    # ---- the kitchen ----------------------------------------------------
    dict(id="s05", src="kitchen", dur=6.0,
         camera=("push", 1.02, 1.14, 0.44, 0.50),
         fx=dict(bulb=(0.555, 0.055, 0.045), motes=(0.10, 0.0, 0.95, 0.8)),
         caption="Nine porches is not a movement, Dorothy.", narration=None),

    dict(id="s06", src="kitchen", dur=5.0,
         camera=("pan", 1.10, 0.68, 0.55, 0.80, 0.55),
         fx=dict(bulb=(0.555, 0.055, 0.045)),
         caption="It's a habit. Habits are invisible.", narration=None),

    # ---- the mother -----------------------------------------------------
    dict(id="s07", src="mother", dur=7.5,
         camera=("push", 1.05, 1.26, 0.60, 0.50),
         fx=dict(daylight=(0.55, 0.42, 0.30, 0.22), motes=(0.40, 0.10, 0.80, 0.90)),
         caption="It's a good day. Everyone's so helpful now.", narration=None),

    dict(id="s08", src="mother", dur=5.5,
         camera=("static", 1.74, 0.70, 0.52),
         fx=dict(daylight=(0.55, 0.42, 0.30, 0.16)),
         caption="That's the Tone, Mom. — I know, honey. Isn't it nice.", narration=None),

    # ---- the census -----------------------------------------------------
    dict(id="s09", src="courthouse", dur=6.5,
         camera=("push", 1.06, 1.34, 0.48, 0.52),
         fx=dict(daylight=(0.62, 0.18, 0.46, 0.10)),
         caption="You'd be surprised what a help you could be to us.", narration=None),

    dict(id="s10", src="courthouse", dur=5.0,
         camera=("static", 1.62, 0.44, 0.50),
         fx=dict(daylight=(0.62, 0.18, 0.46, 0.08)),
         caption="And who files you, Walt? — I'm already filed. It's wonderful.", narration=None),

    # ---- the barn -------------------------------------------------------
    dict(id="s11", src="barn", dur=6.0,
         camera=("push", 1.10, 1.30, 0.44, 0.58),
         fx=dict(bulb=(0.50, 0.13, 0.05), lamplight=(0.755, 0.55, 0.16, 0.35),
                 motes=(0.12, 0.05, 0.90, 0.80)),
         caption="Forty watts. Maybe sixty if I don't care what happens to the tubes.", narration=None),

    dict(id="s12", src="barn", dur=7.5,
         camera=("hand", 1.38, 0.55, 0.56, 0.006),
         fx=dict(bulb=(0.50, 0.13, 0.05), lamplight=(0.755, 0.55, 0.16, 0.30)),
         caption="It stops for nine seconds every eleven minutes. And when it stops\u2014", narration=None),

    # ---- the tower ------------------------------------------------------
    dict(id="s13", src="tower", dur=6.0,
         camera=("push", 1.03, 1.12, 0.52, 0.44),
         fx=dict(rain=1.0, rain_region=(0.0, 0.0, 1.0, 1.0), beacon=(0.53, 0.065),
                 puddle=(0.30, 0.80, 0.75, 0.99, 0.5)),
         caption=None, narration="n3"),

    dict(id="s14", src="tower", dur=4.5,
         camera=("static", 1.85, 0.665, 0.60),
         fx=dict(rain=0.9, beacon=(0.53, 0.065)),
         caption="CORRECTION DAY \u2014 SATURDAY. VOLUNTARY. EVERYONE.", narration=None),

    # ---- the seam -------------------------------------------------------
    dict(id="s15", src="porches", dur=6.0,
         camera=("push", 1.02, 1.10, 0.35, 0.55),
         fx=dict(sweep=(0.0, 0.55, 21.0, 0.30, 1.2), porches_glow=True,
                 motes=(0.0, 0.3, 1.0, 0.95)),
         caption=None, narration="n4"),

    dict(id="s16", src="porches", dur=5.0,
         camera=("pan", 1.16, 0.30, 0.55, 0.78, 0.55),
         fx=dict(porches_glow=True),
         caption="That's what they took. The way we sounded when we weren't careful.", narration=None),

    # ---- the listener ---------------------------------------------------
    dict(id="s17", src="listener", dur=7.0,
         camera=("push", 1.0, 1.09, 0.50, 0.52),
         fx=dict(rain=0.5, rain_region=(0.0, 0.0, 1.0, 0.9), rotors=[(0.50, 0.53, 0.22)],
                 beam_cone=(0.50, 0.46, 0.22), exposure=(1.6, 4.2), misreg=(0.6, -0.5), grain=0.7),
         caption=None, narration="n5"),

    dict(id="s18", src="listener", dur=4.0,
         camera=("static", 1.14, 0.50, 0.48),
         fx=dict(rain=0.5, rotors=[(0.50, 0.53, 0.22)], beam_cone=(0.50, 0.46, 0.22),
                 misreg=(0.6, -0.5), grain=0.7),
         caption="They don't kill. They amend.", narration=None),

    # ---- the broadcast --------------------------------------------------
    dict(id="s19", src="window", dur=5.0,
         camera=("hand", 1.035, 0.56, 0.50, 0.009),
         fx=dict(sweep=(0.0, 0.95, 11.0, 0.42, 2.4),
                 rotors=[(0.638, 0.245, 0.060), (0.688, 0.303, 0.038)],
                 glare=(0.34, 0.10, 0.80, 0.90),
                 static=(1.6, 2.0, 0.35)),
         caption=None, narration="n6"),

    # the four porch lights answering, cut as four beats
    dict(id="s20", src="porches", dur=3.0,
         camera=("push", 1.72, 1.86, 0.245, 0.705),
         fx=dict(porches_glow=True, lights_on=(0.0, 1.2)),
         caption=None, narration="n7"),

    dict(id="s21", src="porches", dur=3.0,
         camera=("push", 1.76, 1.90, 0.675, 0.660),
         fx=dict(porches_glow=True),
         caption=None, narration=None),

    dict(id="s22", src="porches", dur=3.5,
         camera=("push", 1.70, 1.84, 0.845, 0.690),
         fx=dict(porches_glow=True),
         caption=None, narration=None),

    # ---- the door: the closing image ------------------------------------
    dict(id="s23", src="window", dur=4.0,
         camera=("hand", 1.09, 0.56, 0.48, 0.012),
         fx=dict(sweep=(0.0, 0.95, 9.0, 0.46, 3.1), static=(0.0, 0.28, 0.55),
                 glare=(0.34, 0.10, 0.80, 0.90), rotors=[(0.638, 0.245, 0.060)]),
         caption="The cousins are listening. Good.", narration="n8"),

    dict(id="s24", src="door", dur=9.0,
         camera=("push", 1.00, 1.045, 0.50, 0.54),
         fx=dict(rain=0.45, rain_region=(0.40, 0.30, 0.60, 0.66), bulb=(0.497, 0.265, 0.042, "spill"),
                 puddle=(0.42, 0.70, 0.58, 0.80, 0.7)),
         caption="So are we.", narration=None, fade_in=0.45),
]

DURATION = TITLE_DUR + sum(s["dur"] for s in SHOTS) + END_DUR

# Narration cue sheet: (start, end, speaker, text). Timed by the renderer.
CUES = [
    # (fit_start, fallback_start, wav, text)
    (10.6, 10.8, "v01", "They came in the spring. Not with ships. With a sound like a radio left on in another room."),
    (18.2, 18.6, "v02", "By autumn they had the town. Not the houses. The people in them."),
    (27.4, 27.4, "v03", "We were a post office. People brought us things, and we sent them on."),
    (82.4, 82.8, "v04", "Then we found the seam. Nine seconds, every eleven minutes, when the carrier lets go."),
    (93.2, 93.6, "v05", "Nine porches. A radio. Everything the county had left."),
    (103.6, 104.2, "v06", "The listeners are small. Two rotors, no pilot. They don't kill. They file."),
    (115.2, 115.8, "v07", "So we put a tape on the porch, and played the county back to itself."),
    (131.4, 132.0, "v08", "One porch."),
    (133.0, 133.2, "v09", "The cousins are listening. Good."),
    (144.9, 145.2, "v10", "So are we."),
]


def shot_at(t: float):
    """Return (kind, shot_or_None, local_time, u)."""
    if t < TITLE_DUR:
        return "title", None, t, t / TITLE_DUR
    t -= TITLE_DUR
    for s in SHOTS:
        if t < s["dur"]:
            return "shot", s, t, t / s["dur"]
        t -= s["dur"]
    return "end", None, t, min(1.0, t / END_DUR)


def timeline():
    out = [("title", 0.0, TITLE_DUR, None)]
    t = TITLE_DUR
    for s in SHOTS:
        out.append((s["id"], t, s["dur"], s))
        t += s["dur"]
    out.append(("end", t, END_DUR, None))
    return out


def voice_beds(clips: dict[str, tuple[float, float]]) -> list[tuple[float, float, str]]:
    """Where each take actually sits on the timeline: (start, end, wav name).

    ``clips`` maps a wav name to (duration, peak). Long takes are placed so they
    end inside the shot they belong to; short ones are anchored where the beat
    lands and can run over the cut into the next shot.
    """
    LIMITS = {"v01": 21.0, "v02": 24.6, "v03": 33.4, "v04": 89.0, "v05": 98.9,
              "v06": 112.8, "v07": 121.2, "v08": 145.4, "v09": 136.4, "v10": 153.4}
    beds = []
    for (fit, fallback, wav, text) in CUES:
        if wav not in clips:
            continue
        d, _peak = clips[wav]
        start = fit if fit + d <= LIMITS[wav] else fallback
        beds.append((start, start + d, wav))
    return beds
