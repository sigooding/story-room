# NUMBER FOUR WITH A BULLET — production bible

*a short film in twelve drawings · 1965 · 3 min 36 s · 4:3 · 24 fps*

> A tone-deaf pageant runner-up breaks down on a dirt road and discovers that a
> hundred and sixty acres of field corn can sing in four-part harmony. She
> becomes its manager. The record goes to number four. Then it is October again.

---

## 1. The idea

The repo already held two 1974 films. The temptation was to re-skin them. 1965
is only nine years earlier but it is a different *object*: four-colour offset
litho instead of screen print, Eastmancolor instead of faded Ektachrome, hot
magenta instead of burnt orange, a Farfisa instead of a polysynth. So the
print pass, the ink set and the band were all rebuilt from the period rather
than inherited.

The story came from one supplied photograph — a woman in a pink shift dress
standing in headlights on a dirt road between two walls of corn at night. The
question the picture asks is *why is she standing there*, and the least
expected true-sounding answer was: she is conducting.

The comedy only works if the film plays it absolutely straight. Nobody in it
ever remarks that corn cannot sing. The obstacles are logistical — the group
cannot tour, cannot appear on television, and in October the combine comes.
That is the whole joke, and the film never explains it.

## 2. Cast

| | |
|---|---|
| **DARLENE PIKE**, 19 | Pageant runner-up, tone deaf. Pink mod shift dress, white go-go boots, a flashlight for a baton. Discovers the group; manages it; outlives it. |
| **THE SHILOH FOUR** | One hundred and sixty acres of Mueller's field corn. Perfect pitch. No words. |
| **MERLE HASSENPFLUG**, 46 | A&R, Rapids Recording Service, Cedar Rapids. Not a fool. Simply has a question. |
| **THE COMBINE** | Not a villain. A combine. |

The exchange the film is built around:

> — Where's the group?
> — They can't travel.
> — Everybody travels.
> — Not everybody's planted.

## 3. The cut — 24 shots, 3:36

Twelve plates, each used twice: once to establish, once to land. The title card
runs 11.0 s and the end card 12.0 s.

| # | plate | seconds | what |
|---|---|---|---|
| — | title | 0.0 | the title arrives 4.5% oversize and settles; the bullet is punched in at 3.1 |
| 01 | road | 11.0 | the breakdown, headlights on, corn either side |
| 02 | road | 20.5 | *Eleven-forty. Eight miles south of Shiloh.* |
| 03 | boots | 29.5 | white go-go boots in the dirt |
| 04 | hood | 39.5 | the dead engine |
| 05 | corn | 49.0 | the field, not moving |
| 06 | corn | 57.5 | *Not a breath of wind, and all of it moving.* |
| 07 | harmony | 66.0 | the field sings; the rings spread |
| 08 | harmony | 75.0 | *CARLSEN BROTHERS FEED AND SEED* |
| 09 | dash | 83.0 | the radio |
| 10 | dash | 90.0 | *She turned the radio off. The singing did not stop.* |
| 11 | conducting | 96.5 | *Tenors — that is the weather. We are not doing the weather.* |
| 12 | conducting | 106.5 | she has a group |
| 13 | station | 116.0 | — *Where's the group?* |
| 14 | station | 120.6 | — *They can't travel.* |
| 15 | station | 124.8 | — *Everybody travels.* |
| 16 | station | 128.6 | — *Not everybody's planted.* |
| 17 | jukebox | 133.4 | the record, out in the world |
| 18 | jukebox | 142.4 | *No. 4 · with a bullet · week of 13 November 1965* |
| 19 | television | 150.4 | the booking that cannot happen |
| 20 | television | 157.9 | *THE SHILOH FOUR REGRET THAT THEY ARE UNABLE TO APPEAR* |
| 21 | combine | 163.9 | October |
| 22 | combine | 172.4 | the parts stop one at a time |
| 23 | spring | 182.4 | new corn, four inches high |
| 24 | spring | 193.4 | she gives them the note |
| — | end card | 203.9 | |

Shots 13–16 are the only run of four on one plate, and they are the shortest in
the film — 4.6, 4.2, 3.8, 4.8 — accelerating into the punchline. That stretch
carries **no narration at all**: 115.1 to 133.4 is held empty so the four
captions can play as dialogue, in silence, over the record.

Camera: 12 pushes, 6 statics, 3 drifts, 2 pulls, 1 pan. Every shot is one move
and one move only, eased in and out, with the whole frame breathing 0.16%.

## 4. Picture

**Plates.** Twelve illustrated 4:3 plates in one locked style. Plate 01 is a
direct translation of the supplied reference frame, which is kept beside them
as `art/ref_frame_road.jpg`. Six plates are 2048×1536 and six are 1024×768 —
the larger ones are those the camera pushes furthest into.

**Rostrum camera.** `shfilm.py` loads each plate at roughly 1.6× the output
width and takes the frame out of it, so a push is a real move across a larger
sheet rather than an upscale. Framing centres are stored as fractions of the
plate, so replacing a plate does not invalidate the cut.

**Light.** `cornatmos.py` owns the lamps, the moon, the spreading rings when
the field sings, the dial glow, the jukebox, the television, and the motes in
the headlight beams. All drawn per frame, none looped.

**The print pass.** This is what makes it 1965 rather than 1974:

- RGB → CMYK separation, then four halftone screens at the classic offset
  angles — cyan 15°, magenta 75°, yellow 0°, black 45°
- per-unit misregistration, a fraction of a millimetre, different every frame
- coated stock rather than the unbleached paper of the 1974 films
- an Eastmancolor lab curve: lifted blacks, magenta in the shadows
- gate weave, grain, photochemical flicker, gate dust

Cards get a coarser screen (0.55) than shots (0.34), because a title was
printed on a different stock from the picture.

## 5. Sound

**Everything is synthesised except the narration.** No samples, no loops, no
stock music.

`cornscore.py` builds the instruments from first principles: a Farfisa-style
combo organ, a baritone guitar by Karplus–Strong, upright bass, vibraphone,
strings, tambourine, handclaps, kick and snare. The reverb is a spring tank.
`am_radio()` is the speaker chain.

**The Shiloh Four.** The corn is formant synthesis: a glottal pulse train
through four two-pole resonators per voice, on the vowel *oo*. Four parts,
staggered entries, no words — because the group has no words. During the
central cue the four pitches stand at 1.9×, 12.9×, 22.4× and 48.6× above the
surrounding spectrum, so the chord is audible as a chord and not as a texture.

**The score has eleven cues**, mapped shot for shot:

| cue | at | for | rms |
|---|---|---|---|
| title | 0.0 | 11.0 | 0.088 |
| night | 11.0 | 38.0 | 0.052 |
| waking | 49.0 | 17.0 | 0.046 |
| the four | 66.0 | 24.0 | 0.081 |
| taking charge | 90.0 | 26.0 | 0.111 |
| **the hit** | 116.0 | 17.4 | **0.161** |
| jukebox | 133.4 | 17.0 | 0.108 |
| television | 150.4 | 13.5 | 0.084 |
| combine | 163.9 | 18.5 | 0.079 |
| spring | 182.4 | 21.5 | 0.063 |
| end | 203.9 | 12.0 | 0.115 |

The record is **one arrangement heard through three progressively worse
speakers** — an acetate in a Cedar Rapids office, then a jukebox, then the
speaker of a television set. That is the joke, so it has to be the same music
each time, only dirtier. The measured fall is 0.161 → 0.108 → 0.084.

**The combine** is a diesel bed at 27, 41 and 62.5 Hz under chaff noise. In the
20–70 Hz band it reads 88.9 against the rest of the film's 5.4. The four voices
are cut off in turn — and deliberately the wrong way round, bass first, so that
what is left alone in the empty field is a single high voice.

**Narration.** Fourteen takes, 387 words, one voice. Run through a *magnetic*
chain, not the optical one the 1974 films use: 35 mm magnetic film was wider and
steadier, so there is more chest, almost no wow, and the consonants survive.
Every take is levelled to the same loudness so the narrator does not wander.

**The marriage.** `make_audio_sh.py` ducks the score per *take*, not per
syllable — one trapezoid under each paragraph, 0.30 s in and 0.60 s out. The
narrator speaks in continuous sentences, so a sample-accurate sidechain would
only make the score breathe between words. Measured separation under narration:
voice 0.100, score 0.038, **8.4 dB apart**.

The mix is **mono at heart**. 1965 release prints carried one optical track, so
the dry signal sits dead centre and only the spring tank is allowed to spread.
Folded to mono the mix measures 0.1454 against the stereo 0.1457 — nothing
cancels, which is the test a 1965 dubbing mixer actually had to pass.

## 6. Honest limits

- **The plates are generated**, and generated art drifts. Four were corrected
  after review: the car's roof vanished into the treeline on plate 01, the hair
  colour and cut changed across plates 03, 06 and 08, and the front end of the
  car on plate 03 did not match plates 01 and 07. The superseded versions are
  kept in `art/superseded/` rather than deleted, so the drift is auditable.
  Smaller details still vary between plates.

- **Limited animation, deliberately.** Nothing is cel-animated. Figures move by
  camera and light. That is the convention of the period's cheaper animated
  shorts, not a claim of character animation.

- **The corn does not sing in close harmony because singers sang.** It is
  formant synthesis and it sounds like formant synthesis — a good artificial
  choir rather than four people.

- **"Harvest Moon Baby" in `release/` is not the music heard in the film.**
  The 45 is a separate generated recording, kept as a companion artefact. The
  film uses the synthesised arrangement throughout, because the three-speaker
  gag needs one piece of music in the score's own key and tempo, and because
  the group has no words. Treat the 45 as the sleeve, not the soundtrack.

- **Not a 1965 artefact.** Nothing here is archival. The misregistration, the
  dot screens and the lab curve are effects, and the end card says so plainly.

- **The reference frame is credited, not hidden.** `art/ref_frame_road.jpg` is
  the supplied image the film was built from.
