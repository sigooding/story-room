# THE WAR OF THE WORLDS

*a short film in twelve drawings · 1978 · 2 min 7 s · 4:3 · 24 fps*

> It began, as such things do, with a noise in the radio.

A hand-made 1970s-style animated short about a radio repairman who hears the
Martian invasion first as a signal on his bench. The picture is cut from
illustrated plates on a rostrum camera; light, smoke, steam, the red weed and
the projector beam are drawn frame by frame. The score and the radio carrier
are synthesised. The narration is one voice, run through a 1978 optical
chain. Nothing is stock footage and nothing is a loop.

---

## What is here

| file | what |
|---|---|
| `WOTW_screenplay.md` | the full screenplay: twelve scenes, the narration, and the tone notes |
| `PRODUCTION.md` | the production bible: idea, cast, cut, picture, sound, honest limits |
| `art/ref/` | the reference sheets — style frame, character portraits, tripod design, location, shop |
| `art/plates/` | the twelve illustrated plates |
| `release/war_of_the_worlds_master.mp4` | 1152×864 4:3 master with the soundtrack |
| `release/war_of_the_worlds_web.mp4` | 918×688 light copy, same cut |
| `release/war_of_the_worlds_soundtrack.mp3` | score + narration, 256 kbps |
| `release/war_of_the_worlds_contact.jpg` | contact sheet of the whole cut |
| `release/stills/` | key frames from the delivered master |

## The cut

Twelve shots, 2:07. Cold open on a radio bench; close on a tape.

| | |
|---|---|
| 0:00 | title — a suburban street at dusk, a distant tripod |
| 0:08 | the shop; a pulse under the hum |
| 0:17 | Linden Road; Mrs. Harding at the gate |
| 0:27 | the cylinder on the green |
| 0:37 | dawn; the tripod emerges |
| 0:48 | the projector; number 19 loses its roof |
| 0:57 | the cellar; the radio turned up |
| 1:05 | the churchyard; the key; the shadow |
| 1:14 | black smoke rolls down the street |
| 1:23 | the red weed in the gardens |
| 1:33 | the machines stop; one folds |
| 1:43 | first light on the burnt street |
| 1:51 | the shop, a week later; the tape |
| 2:00 | end card — *the invaders were defeated by microbes* |

## Re-rendering

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r ../requirements.txt

python score.py          # the score alone        -> out/score.wav
python make_audio.py     # score + narration      -> out/soundtrack.wav
python export.py         # the master             -> release/war_of_the_worlds_master.mp4
python export.py --preset web
python export.py --stills 12,48,96     # check frames
python export.py --contact             # contact sheet
```

Frames are cached under `out/frames/<preset>/` and written atomically, so an
interrupted render resumes. A full 4:3 master is 3,048 frames; at roughly
0.25 s/frame on two workers it takes about ten minutes. Rendering is
deterministic for a given preset.

Narration is generated separately into `out/voice/v01–v10.mp3` and converted by
`make_audio.py`; without those files the film renders with score and sound
design only, and the captions carry the story.

## How it is made

```
art/ref/        the reference sheets that locked the look
art/plates/     the twelve plates
plstyle.py      palette, textures, the letterpress caption builder
atmos.py        steam, smoke, the projector beam, dust, the print pass
wotwfilm.py     rostrum camera, shot compositing, title and end cards
shots.py        the cut: durations, camera moves, effects, narration beds
score.py        the score and the carrier, synthesised
make_audio.py   narration takes, radio chain, mix
export.py       frame cache, parallel render, encode
```

**Plates.** Each shot is an illustrated 4:3 plate generated to one locked style,
using the style sheet as a reference and the character portraits for identity.
The reference sheets were made first, then approved, then used as inputs for
every plate. The tripod design sheet is reused for every machine so that the
three legs, the head and the projector arm stay recognisable.

**Rostrum camera.** `wotwfilm.camera_frame` treats each plate as a sheet: a
slow push, a pull, a lateral pan, or a nervous handheld drift. Every move is
eased; every frame also gets a whisper of lens softness. A camera z of 1.0 is a
true cover crop, so a close-up has to be asked for.

**Light and weather.** `atmos.py` owns the lamps and the weather: the shop's
tungsten bulb, the street lamps, the cylinder's amber seams, the projector's
white-hot line, steam, black smoke, dust and the print pass. The projector beam
is drawn as a thin additive line with a hard core and a soft halo; it never
casts a shadow, because it is a print, not a physical light.

**Score.** `score.py` synthesises the whole thing: detuned pads, a breathy
lead, a woody pulse for the carrier, a sine bass, mechanical throbs for the
tripods, tape wow, gate clicks, hiss, projector hum and an optical roll-off.

**Narration.** Ten takes, trimmed and levelled, band-limited to 70 Hz–6 kHz
with a presence lift, a whisper of wow, a small wooden room, and print-through.
The score ducks under the voice; the voice sits forward in the centre.

**Titles.** The title is set in a 1970s display face over a printed street;
the end card is one lamp on a black field and the line that closes the film.

## Limits, honestly

- **Limited animation, deliberately.** Figures move by camera and light rather
  than by cel replacement; the film has no walk cycles. That is the 1970s TV
  convention being imitated, not a claim of full character animation.
- **Generated plates.** Identity is held by reference images and repeated
  prompting, not by a rig; small details drift between plates.
- **One voice.** All ten narration beats are a single registered voice; the
  on-screen company are not voiced.
- **The creature is not shown whole.** The tripod is seen; the Martian inside
  it is not. That is a directorial choice.
- **Not a 1978 artefact.** The grain and wobble are generated, and the end card
  says so plainly.
- **The feature does not exist.** The screenplay's closing note is the whole
  film; there is no expanded cut.
