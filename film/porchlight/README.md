# PORCHLIGHT

*a short film in eleven drawings · 1974 · 2 min 34 s · 4:3 · 24 fps*

> They came in the spring. Not with ships. With a sound like a radio left on in
> another room.

A hand-made 1970s-style animated short about a resistance that is nine porch
lights and a radio, and a mother who has been **amended** and is doing fine.

The picture is cut from illustrated plates on a rostrum camera. Light, weather,
searchlights, static and dust are drawn frame by frame. The score and the radio
carrier are synthesised. The narration is one voice, run through a 1974 optical
chain. Nothing is stock footage and nothing is a loop.

---

## What is here

| file | what |
| --- | --- |
| `PORCHLIGHT_screenplay.md` | the full screenplay: 13 scenes, plus the shape of the 104-minute feature |
| `PRODUCTION.md` | the production bible: idea, cut, picture, sound, honest limits |
| `release/porchlight_master.mp4` | 1152×864 4:3 master with the soundtrack |
| `release/porchlight_web.mp4` | 918×688 light copy, same cut |
| `release/porchlight_soundtrack.mp3` | score + narration, 256 kbps |
| `release/porchlight_contact.jpg` | contact sheet of the whole cut |
| `release/stills/` | key frames from the delivered master |
| `index.html` + `serve.py` | the preview reel: a page over the web cut, with a range-capable static server (`python serve.py 8000`) |
| `art/` | the eleven plates, the two supplied reference frames, and `art/retired/` (plates the correction pass replaced) |

## The cut

24 shots, 2 min 34 s. Cold open on a window; close on a doorway.

| | |
|---|---|
| 0:00 | title — a road, one porch light, two cousins in the sky |
| 0:09 | the window; a searchlight rakes the rooflines |
| 0:22 | the porch in the rain — the rule of the house |
| 0:33 | the kitchen — Eli, Dutch, and why a habit is invisible |
| 0:44 | Bea, amended, humming; *isn't it nice* |
| 0:57 | the census — Walt Prosser, already filed |
| 1:08 | the barn — forty watts, *maybe sixty* |
| 1:22 | the tower — Correction Day, voluntary, everyone |
| 1:32 | the seam, and the county heard inside it |
| 1:43 | the listener |
| 1:54 | the broadcast: one porch, another, another |
| 2:09 | the window: *the cousins are listening* |
| 2:13 | the doorway: *so are we* |
| 2:22 | epilogue — *somebody has to keep it lit* |

## Re-rendering

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r ../requirements.txt

python score.py          # the score alone        -> out/score.wav
python make_audio.py     # score + narration      -> out/soundtrack.wav
python export_ph.py      # the master             -> out/porchlight_master.mp4
python export_ph.py --preset web
python export_ph.py --stills 12,48,96     # check frames
python export_ph.py --contact             # contact sheet
```

Frames are cached under `out/frames/<preset>/` and written atomically, so an
interrupted render resumes. A full 4:3 master is 3,708 frames; at roughly
0.25 s/frame on two workers it takes about thirteen minutes. Rendering is
deterministic for a given preset.

Narration is generated separately into `out/voice/v01–v10.mp3` and converted by
`make_audio.py`; without those files the film renders with score and sound
design only, and the captions carry the story.

## How it is made

```
art/            eleven plates and the two supplied reference frames
plstyle.py      inks, easing, textures, the letterpress caption builder
atmos.py        lamps, rain, searchlight bands, static, dust, the print pass
phfilm.py       rostrum camera, shot compositing, title and end cards
shots_ph.py     the cut: durations, camera moves, effects, narration beds
score.py        the score and the carrier, synthesised
make_audio.py   narration takes, radio chain, mix
export_ph.py    frame cache, parallel render, encode
```

**Plates.** Generated to a locked 1970s screen-print style — avocado, mustard,
rust, heavy ink, halftone — using the supplied illustration as a style reference
so the parlour, the porch and the drones stay in one world. The second supplied
frame is the closing shot.

**Rostrum camera.** Each shot is one move — push, pull, pan, or a nervous
handheld drift — eased in and out, with a whisper of lens softness.

**Light.** Per-plate bulb positions in frame coordinates, so the porch bulb, the
barn lamp, the beacon and the listener's cone all breathe on their own curves.
Rain is drawn as printed dashes with analytic motion, confined to where rain is
falling.

**Print pass.** Misregistered channel passes, a dot screen, press blotches, two
octaves of animated grain, sub-pixel gate weave, photochemical flicker, dust and
the occasional gate hair, then a warm-toe/cool-shoulder lab push.

**Score.** Detuned pads held on a real sustain, a breathy flute lead, a celesta,
a sine bass, tape wow,
gate clicks on the cuts, and the occupation itself as a 57 Hz carrier with a
nine-second seam every eleven minutes.

**Narration.** Ten takes, trimmed and levelled, band-limited to 70 Hz–6 kHz with
a presence lift, a whisper of wow and a small wooden room, sitting under the
score, which steps back when she speaks.

## Limits, honestly

- **Limited animation, deliberately** — camera, light and weather, not cel
  replacement. No walk cycles, no lip-sync.
- **Generated plates** — identity held by reference images, not a rig; a few
  details drift between plates.
- **One narrator, no on-screen voices.** The company are carried by captions.
- **The feature does not exist.** Its shape is in the screenplay; only the short
  is rendered.
- **Not a 1974 artefact.** The grain and misregistration are generated, and the
  end card says so plainly.

See `PRODUCTION.md` for the fuller notes.
