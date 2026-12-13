# NUMBER FOUR WITH A BULLET

*a short film in twelve drawings · 1965 · 3 min 36 s · 4:3 · 24 fps*

> A tone-deaf pageant runner-up breaks down on a dirt road and discovers that a
> hundred and sixty acres of field corn can sing in four-part harmony.
> She becomes its manager. The record goes to number four.
> Then it is October again.

A hand-made 1965-style animated short. Four-colour offset litho on coated
stock — cyan, magenta, yellow and black on their own rotated screens, each one
a fraction out of register — run through an Eastmancolor lab curve, gate weave
and dust.

The picture is cut from illustrated plates on a rostrum camera. Light, the
moon, the spreading rings when the field sings, the dial, the jukebox and the
television are drawn frame by frame. The score is synthesised from scratch,
instrument by instrument, including the corn. The narration is one voice
through a 1965 magnetic chain. Nothing is stock and nothing is a loop.

Nobody in the film ever remarks that corn cannot sing.

---

## What is here

| file | what |
| --- | --- |
| `SHILOH_screenplay.md` | the full screenplay, plus the shape of the feature |
| `PRODUCTION.md` | the production bible: idea, cut, picture, sound, honest limits |
| `release/number_four_with_a_bullet_master.mp4` | 1152×864 4:3 master with the soundtrack |
| `release/number_four_with_a_bullet_web.mp4` | 912×684 light copy, same cut |
| `release/number_four_with_a_bullet_soundtrack.mp3` | score + narration, as heard in the film |
| `release/number_four_with_a_bullet_score.mp3` | the score alone, no narration |
| `release/HARVEST_MOON_BABY_the_Shiloh_Four_1965.mp3` | the 45, as a companion artefact — **not** the music in the film (see below) |
| `release/number_four_with_a_bullet_contact.jpg` | contact sheet of the whole cut |
| `release/stills/` | key frames from the delivered master |
| `art/` | the twelve plates, the supplied reference frame, and `art/superseded/` |
| `audio/` | the fourteen narration takes as delivered |

## The cut

24 shots, 3 min 36 s. Opens on a dead engine; closes on a raised hand.

| | |
|---|---|
| 0:00 | title — *NUMBER FOUR WITH A BULLET* |
| 0:11 | the road, the headlights, the corn either side |
| 0:29 | white go-go boots in the dirt |
| 0:39 | the dead engine |
| 0:49 | the field — *not a breath of wind, and all of it moving* |
| 1:06 | the field sings |
| 1:23 | *she turned the radio off. The singing did not stop.* |
| 1:36 | *tenors — that is the weather. We are not doing the weather.* |
| 1:56 | Cedar Rapids: *where's the group?* … *not everybody's planted* |
| 2:13 | the jukebox — no. 4, with a bullet |
| 2:30 | *the Shiloh Four regret that they are unable to appear* |
| 2:44 | October |
| 3:02 | spring, four inches high |
| 3:24 | end card |

## Re-rendering

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r ../requirements.txt
```

```bash
python cornmusic.py
```

```bash
python make_audio_sh.py
```

```bash
python export_sh.py --preset master --workers 4
```

```bash
python export_sh.py --preset web --workers 4
```

```bash
python export_sh.py --stills 12,1600,3200 --contact
```

Frames are cached per preset under `out/frames/`, written atomically, so an
interrupted render resumes instead of starting over and a re-encode after a
tweak skips work already done. Rendering is deterministic: `--workers 4`
produces the same cut as `--workers 1`.

A full master is 5,182 frames and takes about twelve minutes on four cores.

## How it is made

```
art/              the twelve plates, the reference frame, superseded versions
cornstyle.py      the 1965 ink set, easing, mattes, type helpers
cornatmos.py      lamps, moon, rings, beams, motes — and the litho press
shots_sh.py       the cut: durations, camera moves, captions, narration times
shfilm.py         rostrum camera, shot compositing, title and end cards
cornscore.py      the instruments, from oscillators up — including the voices
cornmusic.py      the arrangement: eleven cues, mapped shot for shot
make_audio_sh.py  the marriage: score ducked under narration -> soundtrack.wav
export_sh.py      the video export tool
```

**The 1965 press.** `litho_pass()` separates to CMYK and screens each unit at
its own angle — cyan 15°, magenta 75°, yellow 0°, black 45° — then slips each
one out of register by a fraction of a millimetre, differently every frame.
This is the single thing that makes the film read as 1965 rather than as the
1974 screen-print of the other two films in this repo.

**The corn.** Four-part harmony from formant synthesis: a glottal pulse train
through four two-pole resonators per voice, on *oo*, no words. Bottom-up
entries a bar apart as the rings spread on screen.

**One song, three speakers.** The record is a single arrangement played back
through an acetate in a Cedar Rapids office, then a jukebox, then a television
— the same music each time, progressively dirtier. Measured: 0.161, 0.108,
0.084 rms.

**Mono at heart.** 1965 prints carried one optical track, so the dry mix sits
dead centre and only the spring tank spreads. Fold it to mono and nothing
cancels.

## A note on the 45

`release/HARVEST_MOON_BABY_the_Shiloh_Four_1965.mp3` is a separately generated
recording of the group's hit, kept as a companion artefact — the sleeve, not
the soundtrack. The film itself uses the synthesised arrangement throughout,
for two reasons: the three-speaker gag needs one piece of music in the score's
own key and tempo, and the Shiloh Four have no words.

## Limits, honestly

See [`PRODUCTION.md`](PRODUCTION.md) §6 in full. The short version: the plates
are generated and four had to be corrected for continuity (the superseded
versions are kept, not deleted); nothing is cel-animated; the choir is
synthesis, not singers; and none of this is an archival 1965 print — the
misregistration and the lab curve are effects, and the end card says so.
