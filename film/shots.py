"""The cut: every shot, its length, its camera move, its light and weather."""

from __future__ import annotations

# camera: ("push", z0, z1, ax, ay) | ("pull", z0, z1, ax, ay)
#         ("pan", z, ax0, ay0, ax1, ay1) | ("static", z, ax, ay)
# ax/ay are the focus point in frame fractions (0..1).

SHOTS = [
    # --- 1. THE BOY ------------------------------------------------------
    dict(id="s01", src="09_bedroom", dur=7.0,
         camera=("push", 1.02, 1.07, 0.34, 0.55),
         fx=dict(glow=True),
         caption=None, fade_in=0.6),
    dict(id="s02", src="09_bedroom", dur=4.5,
         camera=("pan", 1.03, 0.36, 0.50, 0.70, 0.36),
         fx=dict(glow=True, blink=True),
         caption="Every night, a beam found his window."),

    # --- 2. THE HANDOVER -------------------------------------------------
    dict(id="s03", src="01_cliff", dur=7.0,
         camera=("push", 1.02, 1.08, 0.42, 0.44),
         fx=dict(glow=True),
         caption=None, fade_in=0.5),
    dict(id="s04", src="01_cliff", dur=5.5,
         camera=("push", 1.04, 1.12, 0.60, 0.34),
         fx=dict(glow=True),
         caption="He kept the light thirty-one years."),

    # --- 3. THE KEEPING --------------------------------------------------
    dict(id="s05", src="02_lantern", dur=5.0,
         camera=("pan", 1.03, 0.64, 0.44, 0.52, 0.46),
         fx=dict(glow=True),
         caption="And it kept him."),
    dict(id="s06", src="10_lighthouse", dur=7.0,
         camera=("pan", 1.10, 0.46, 0.56, 0.74, 0.44),
         fx=dict(glow=True),
         caption="Two hundred and six steps. Twice a night."),
    dict(id="s07", src="11_beam", dur=7.0,
         camera=("push", 1.04, 1.16, 0.62, 0.52),
         fx=dict(glow=True, sweep=True),
         caption="Out there, someone was always looking back."),

    # --- 4. THE STORM ----------------------------------------------------
    dict(id="s08", src="12_ship", dur=6.0,
         camera=("push", 1.05, 1.13, 0.70, 0.55),
         fx=dict(glow=True, glitter=(0.55, 0.80, 0.4), rain=0.7),
         caption="One winter, the sea came for the boat.", flash_in=True),
    dict(id="s09", src="04_storm", dur=6.5,
         camera=("push", 1.02, 1.09, 0.40, 0.40),
         fx=dict(glow=True, rain=1.0, wind=0.7, lightning=0.9),
         caption=None),
    dict(id="s10", src="04_storm", dur=4.5,
         camera=("push", 1.05, 1.13, 0.44, 0.32),
         fx=dict(glow=True, rain=1.0, lightning=0.4),
         caption="The wind took the lantern out of his hand."),

    # --- 5. THE DARK -----------------------------------------------------
    dict(id="s11", src="05_dark", dur=7.0,
         camera=("pull", 1.10, 1.02, 0.32, 0.24),
         fx=dict(glow=True, glitter=(0.40, 0.62, 0.2)),
         caption="And the dark came up like water."),
    dict(id="s12", src="05_dark", dur=3.5,
         camera=("static", 1.03, 0.5, 0.4),
         fx=dict(glow=False),
         caption="Nobody saw it go out."),

    # --- 6. THE ANSWER ---------------------------------------------------
    dict(id="s13", src="06_whale", dur=8.0,
         camera=("pull", 1.30, 0.86, 0.50, 0.50),
         fx=dict(glow=True, embers=(0.12, 0.62, 0.94, 0.92), glitter=(0.62, 0.86, 0.45)),
         caption="Something remembered the light.", fade_in=0.45),
    dict(id="s14", src="06_whale", dur=5.5,
         camera=("push", 0.90, 1.02, 0.50, 0.52),
         fx=dict(glow=True, embers=(0.20, 0.58, 0.80, 0.88)),
         caption=None),

    # --- 7. THE ANSWERING TOWN ------------------------------------------
    dict(id="s15", src="07_town", dur=8.0,
         camera=("pan", 1.12, 0.44, 0.56, 0.84, 0.50),
         fx=dict(glow=True, glitter=(0.62, 0.88, 0.7), blink=True),
         caption="And every window on the coast"),
    dict(id="s16", src="07_town", dur=4.0,
         camera=("static", 1.06, 0.5, 0.45),
         fx=dict(glow=True),
         caption="learned his name."),

    # --- 8. FIRST LIGHT --------------------------------------------------
    dict(id="s17", src="08_dawn", dur=9.0,
         camera=("pull", 1.12, 1.02, 0.42, 0.54),
         fx=dict(glow=True, glitter=(0.66, 0.80, 0.4), rings=(0.735, 0.34, 0.20)),
         caption=None, fade_in=0.7),
    dict(id="s18", src="08_dawn", dur=5.5,
         camera=("push", 1.06, 1.14, 0.30, 0.62),
         fx=dict(glow=True),
         caption="He never kept it alone."),
]

TITLE_DUR = 9.0
END_DUR = 12.0
DURATION = TITLE_DUR + sum(s["dur"] for s in SHOTS) + END_DUR


def shot_at(t: float):
    """Return (kind, shot_name, local_progress, local_time, shot_or_None)."""
    if t < TITLE_DUR:
        return "title", "title", t / TITLE_DUR, t, None
    t -= TITLE_DUR
    for s in SHOTS:
        if t < s["dur"]:
            return "shot", s["id"], t / s["dur"], t, s
        t -= s["dur"]
    return "end", "end", min(1.0, t / END_DUR), t, None


def timeline():
    out = [("title", 0.0, TITLE_DUR, None)]
    t = TITLE_DUR
    for s in SHOTS:
        out.append((s["id"], t, s["dur"], s))
        t += s["dur"]
    out.append(("end", t, END_DUR, None))
    return out
