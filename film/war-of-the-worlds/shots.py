"""THE WAR OF THE WORLDS — the cut.

Camera: ("push", z0, z1, ax, ay) | ("pull", z0, z1, ax, ay)
        ("pan", z, ax0, ay0, ax1, ay1) | ("static", z, ax, ay)
        ("hand", z, ax, ay, amp)  -- a nervous handheld drift

The film is narrated by Arthur Bell, a radio repairman. The camera stays
close to ordinary objects — a dial, a cup, a bicycle wheel — and lets the
machines enter the domestic frame.

Plates are 4:3 and were generated against the reference sheets in art/ref/.
"""

from __future__ import annotations

HERE = "art/plates"

PLATES = {
    "shop":       HERE + "/plate_01_shop.png",
    "street":     HERE + "/plate_02_street.png",
    "cylinder":   HERE + "/plate_03_cylinder.png",
    "tripod":     HERE + "/plate_04_tripod.png",
    "heatray":    HERE + "/plate_05_heatray.png",
    "cellar":     HERE + "/plate_06_cellar.png",
    "curate":     HERE + "/plate_07_curate.png",
    "smoke":      HERE + "/plate_08_smoke.png",
    "redweed":    HERE + "/plate_09_redweed.png",
    "collapse":   HERE + "/plate_10_collapse.png",
    "dawn":       HERE + "/plate_11_dawn.png",
    "aftermath":  HERE + "/plate_12_aftermath.png",
}

TITLE_DUR = 8.0
END_DUR = 9.0

SHOTS = [
    # ---- the shop: a noise in the radio ----------------------------------
    dict(id="s01", src="shop", dur=9.0,
         camera=("push", 1.00, 1.05, 0.50, 0.48),
         fx=dict(bulb=(0.55, 0.24, 0.045), motes=(0.10, 0.05, 0.95, 0.85)),
         caption=None, narration="n1"),

    # ---- the street: an ordinary Tuesday ---------------------------------
    dict(id="s02", src="street", dur=9.5,
         camera=("pan", 1.02, 0.34, 0.52, 0.66, 0.52),
         fx=dict(bulb=(0.29, 0.20, 0.050, "spill"),
                 motes=(0.20, 0.10, 0.80, 0.75)),
         caption=None, narration="n2"),

    # ---- the cylinder -----------------------------------------------------
    dict(id="s03", src="cylinder", dur=10.0,
         camera=("push", 1.02, 1.12, 0.50, 0.52),
         fx=dict(steam=(0.50, 0.50, 0.16, 0.9), glow=(0.50, 0.56, 0.10, 0.35),
                 motes=(0.20, 0.30, 0.80, 0.90)),
         caption=None, narration="n3"),

    # ---- the tripod -------------------------------------------------------
    dict(id="s04", src="tripod", dur=11.0,
         camera=("pull", 1.12, 1.02, 0.50, 0.46),
         fx=dict(motes=(0.05, 0.15, 0.95, 0.80)),
         caption=None, narration="n4"),

    # ---- the projector ----------------------------------------------------
    dict(id="s05", src="heatray", dur=9.0,
         camera=("hand", 1.06, 0.56, 0.48, 0.012),
         fx=dict(heatray=(0.62, 0.46, 0.36, 0.30, 1.0), motes=(0.10, 0.10, 0.90, 0.90)),
         caption=None, narration="n5"),

    # ---- the cellar -------------------------------------------------------
    dict(id="s06", src="cellar", dur=8.5,
         camera=("push", 1.02, 1.10, 0.50, 0.50),
         fx=dict(bulb=(0.55, 0.22, 0.045), motes=(0.10, 0.10, 0.90, 0.80)),
         caption=None, narration="n6"),

    # ---- the churchyard ---------------------------------------------------
    dict(id="s07", src="curate", dur=7.5,
         camera=("static", 1.12, 0.50, 0.50),
         fx=dict(daylight=(0.55, 0.20, 0.35, 0.12), motes=(0.10, 0.10, 0.90, 0.80)),
         caption=None, narration="n7"),

    # ---- the smoke --------------------------------------------------------
    dict(id="s08", src="smoke", dur=9.0,
         camera=("pan", 1.04, 0.30, 0.55, 0.70, 0.55),
         fx=dict(smoke=(0.35, 0.35, 0.95, 0.12), motes=(0.10, 0.10, 0.90, 0.80)),
         caption=None, narration="n8"),

    # ---- the red weed -----------------------------------------------------
    dict(id="s09", src="redweed", dur=9.5,
         camera=("push", 1.02, 1.14, 0.50, 0.55),
         fx=dict(glow=(0.50, 0.62, 0.24, 0.08, "rust"), motes=(0.10, 0.10, 0.90, 0.90)),
         caption=None, narration="n9"),

    # ---- the collapse -----------------------------------------------------
    dict(id="s10", src="collapse", dur=10.0,
         camera=("pull", 1.12, 1.00, 0.50, 0.48),
         fx=dict(motes=(0.05, 0.10, 0.95, 0.85), smoke=(0.50, 0.30, 0.75, 0.06)),
         caption=None, narration="n10"),

    # ---- first light ------------------------------------------------------
    dict(id="s11", src="dawn", dur=8.0,
         camera=("static", 1.12, 0.50, 0.52),
         fx=dict(daylight=(0.55, 0.20, 0.38, 0.18), motes=(0.10, 0.10, 0.90, 0.85)),
         caption=None, narration="n11"),

    # ---- the shop, a week later ------------------------------------------
    dict(id="s12", src="aftermath", dur=9.0,
         camera=("static", 1.04, 0.50, 0.50),
         fx=dict(bulb=(0.55, 0.24, 0.045), motes=(0.10, 0.05, 0.95, 0.85)),
         caption=None, narration="n12", fade_in=0.45),
]

DURATION = TITLE_DUR + sum(s["dur"] for s in SHOTS) + END_DUR

# Narration cue sheet: (fit_start, fallback_start, wav, text).
# Timed by the renderer; the voice bed is placed so it ends inside its shot.
CUES = [
    (11.0, 11.4, "v01", "It began, as such things do, with a noise in the radio."),
    (19.5, 19.9, "v02", "The signal came in at half past nine on a Tuesday. I was selling a television set to a man who didn't want one."),
    (28.5, 28.9, "v03", "By midnight there was a cylinder in the park. It made a sound like a kettle left on."),
    (38.5, 38.9, "v04", "They came out at dawn. Not men. Not machines, exactly. Something between the two, and very tall."),
    (49.0, 49.4, "v05", "The first house went at half past five. There was no explosion — just a white line, and then the roof was gone."),
    (58.0, 58.4, "v06", "We did what people do. We went downstairs and turned the radio up."),
    (66.0, 66.4, "v07", "The curate came past with an umbrella. He said he was looking for the vicarage key. He found it."),
    (74.0, 74.4, "v08", "Then the smoke came. It wasn't smoke, exactly. It was a gas, and it made the whole street cough."),
    (83.0, 83.4, "v09", "By the third day the red weed was in the gutters. Warm to the touch. It smelled of iron."),
    (93.0, 93.4, "v10", "The machines stopped. One by one. Not for want of power. For want of time."),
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


def voice_beds(clips: dict[str, tuple[float, float]]):
    """Where each take actually sits on the timeline: (start, end, wav name).

    ``clips`` maps a wav name to (duration, peak). Long takes are placed so they
    end inside the shot they belong to; short ones are anchored where the beat
    lands and can run over the cut into the next shot.
    """
    LIMITS = {
        "v01": 16.8, "v02": 26.3, "v03": 36.3, "v04": 47.3,
        "v05": 56.3, "v06": 64.8, "v07": 72.3, "v08": 81.3,
        "v09": 90.8, "v10": 100.8,
    }
    beds = []
    for (fit, fallback, wav, text) in CUES:
        if wav not in clips:
            continue
        d, _peak = clips[wav]
        start = fit if fit + d <= LIMITS[wav] else fallback
        beds.append((start, start + d, wav))
    return beds
