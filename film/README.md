# THE LANTERN KEEPER

*a short film in eight drawings · 1974 · 2 min 12 s · 4:3 · 24 fps*

> He kept the light thirty-one years. And it kept him.
> One winter the sea came for the boat, the wind took the lantern out of his hand,
> and the dark came up like water. Then something remembered the light.

A hand-made 1970s-style animated short: flat screen-printed inks on unbleached
stock, warm halftone, misregistered colour passes, gate hair and dust. The
picture is cut from illustrated plates on a rostrum camera; the light, weather,
titles and score are generated frame by frame.

---

## Output

| file | what |
| --- | --- |
| `out/the_lantern_keeper_master.mp4` | 1280×960 WPA 4:3 master (≈13 Mbps) |
| `out/the_lantern_keeper_web.mp4` | lighter streaming copy, same picture |
| `out/the_lantern_keeper_hd.mp4` | 1920×1080, 4:3 picture on a bled ink matte |
| `out/the_lantern_keeper_square.mp4` | 1080×1080 for social (mounted) |
| `out/the_lantern_keeper_vertical.mp4` | 1080×1920 for phones, with programme slug |
| `out/the_lantern_keeper_pal.mp4` | 720×576 PAL |
| `out/soundtrack.wav` | the score, 44.1 kHz stereo |
| `out/contact.png` | contact sheet of the whole cut |
| `art/` | the illustrated plates and character sheets |

## Exporting

```bash
# once, to set up a render environment
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
# one command for the master, score and encode
python export.py

# other deliveries (the 4:3 picture is mounted, never cropped into mush)
python export.py --preset hd
python export.py --preset square
python export.py --preset vertical
python export.py --preset pal

# a few frames, or a contact sheet
python export.py --stills 12,48,96
python export.py --contact

# a lighter copy of the master for the preview page
python make_web.py
```

Frames are cached per preset under `out/frames/`, so a re-encode after a tweak
skips work it has already done. `--clean` deletes the frames once the MP4
exists. A full 4:3 render is about 3,200 frames; at roughly 1 fps on one core
it takes about an hour.

### Using the GPU

The drawing itself is CPU work (Pillow and NumPy), but two things speed up a
render a lot:

```bash
python export.py --encoders          # what can this machine do?
python export.py --preset master     # GPU encode if there is one, else x264
python export.py --encoder nvenc     # pin a GPU encoder
python export.py --encoder cpu       # pin libx264
python export.py --workers 4         # render frames in parallel
```

`--encoder auto` (the default) probes for NVENC, Quick Sync, AMF, VAAPI and
VideoToolbox by running a real one-frame test encode, so a compiled-in encoder
with no driver behind it falls back to `libx264` instead of failing halfway
through. Each encoder gets the constant-quality setting that matches its own
scale, and the per-preset bitrate cap still applies so the master does not
balloon. `STORY_ROOM_ENCODER=nvenc` sets it for a whole shell.

Frames render in parallel processes by default, as many as the machine's RAM
allows (roughly 700 MB each); `--workers 1` forces a serial run. Rendering is
deterministic, so `--workers 8` produces a byte-identical cut to `--workers 1`.

Note the GPU only accelerates the **encode**, not the drawing. Going from
1 fps to 30 fps would mean moving the print pass to a shader or
`cupy`/`torch` — a much larger change than swapping the encoder.

## The cut

131.5 seconds, 24 fps, 1280×960, screen-printed on paper.

| # | plate | shot | seconds |
| --- | --- | --- | --- |
| — | title card | *THE LANTERN KEEPER*, built beat by beat | 9.0 |
| 01 | `09_bedroom` | the boy asleep, lantern on the nightstand | 7.0 |
| 02 | `09_bedroom` | pan to the round window — a beam finds him | 4.5 |
| 03 | `01_cliff` | the handover on the headland | 7.0 |
| 04 | `01_cliff` | the old man alone against the sun | 5.5 |
| 05 | `02_lantern` | his hand on the bail — "and it kept him" | 5.0 |
| 06 | `10_lighthouse` | two hundred and six steps, twice a night | 7.0 |
| 07 | `11_beam` | the lens room; the ship far out | 7.0 |
| 08 | `12_ship` | the boat in the beam — "the sea came for the boat" | 6.0 |
| 09 | `04_storm` | the squall: rain, wind, lightning | 6.5 |
| 10 | `04_storm` | the wind takes the lantern out of his hand | 4.5 |
| 11 | `05_dark` | the tower unlit — "the dark came up like water" | 7.0 |
| 12 | `05_dark` | "nobody saw it go out" | 3.5 |
| 13 | `06_whale` | the whale surfaces, the light inside it | 8.0 |
| 14 | `06_whale` | embers off the water | 5.5 |
| 15 | `07_town` | every window on the coast lights | 8.0 |
| 16 | `07_town` | "learned his name" | 4.0 |
| 17 | `08_dawn` | first light: sun, sea and gulls, panning to the keeper | 9.0 |
| 18 | `08_dawn` | "he never kept it alone" — pulls back to the sun | 5.5 |
| — | end card | *for the ones who keep the light* | 12.0 |

## How it is made

```
art/            illustrated plates and character references (generated)
characters.py   the cel figure library (hand, keeper, boy, lantern, gulls)
style.py        inks sampled from the plates, easing, text helpers
light.py        lantern glows, sea glitter, rain, wind, lightning, embers
cards.py        title and end cards, drawn and screen-printed to match
shots.py        the cut: durations, camera moves, which effects fire
film.py         rostrum camera, shot compositing, the print/telecine pass
soundtrack.py   the score: pads, lead, arp, bass, hiss, tape wow
export.py       the video export tool
```

**Plates.** Each shot is an illustrated 4:3 plate generated in a single locked
style, using the hero plate as a style reference and the character sheets as
identity references so the keeper, the boy and the lantern stay recognisable
from shot to shot. `art/char_old_man.png`, `art/char_boy.png` and
`art/char_lantern.png` are those references.

**Rostrum camera.** `film.py` treats each plate as a sheet on a rostrum. Every
shot is one move — a slow dolly in, a pull out, or a lateral pan at a fixed
height — eased in and out, with the whole frame breathing by a pixel or so.

**Light.** `light.py` owns per-plate glow centres in frame coordinates, so the
held lantern, the lamp room, the moon, the whale's heart and the town windows
all breathe on their own curves. Rain, wind, lightning, sea glitter and embers
are drawn per frame, not looped.

**Print pass.** Every finished frame goes through `Studio.print_pass`: three
misregistered ink passes, a fine halftone screen, paper fibre and stains,
photochemical flicker, gate weave, dust and the occasional gate hair.

**Score.** `soundtrack.py` synthesises everything: detuned polysynth pads, a
breathy lead with noise, a soft arpeggio, a sine bass, surf and storm noise
swells, projector hum, tape hiss, gate clicks on the cut points, and a tape
wow-and-flutter pass before a gentle 12 kHz roll-off.

**Titles.** `cards.py` sets the title in Shrikhand with a rusty offset shadow,
and the captions in Special Elite on a slate slab, drawn to match the plates
rather than typeset over them.

## Regenerating

The plates are in `art/`. To replace one, keep the filename and re-run
`python export.py --stills <t>` to check the framing, then re-export. Camera
moves and captions live in `shots.py`; glow positions in `light.py`.

## Limits, honestly

- **Limited animation, deliberately.** Figures move by camera and light rather
  than by cel replacement; the film has no walk cycles. That is the 70s
  limited-animation convention the piece is imitating, not a claim of full
  character animation.
- **Generated plates.** The background art is generated to a locked style;
  character consistency is held by reference sheets, not by a rig. A few shots
  drift in small details (the keeper's coat reads olive in some plates, teal in
  others).
- **Synthetic score.** No live instruments and no vocals. It is intentionally
  a small ensemble.
- **Not a 1974 artefact.** No claim that any of this is a real archival print;
  the grain and misregistration are effects, and the end card states the
  production plainly.
- **Non-4:3 deliveries are mounted, not re-shot.** 16:9, square and vertical
  put the 4:3 picture on a bled ink matte (vertical adds a programme slug).
  Cropping the art to fill 16:9 turned the plates to mush at these camera
  heights, so the honest choice was to keep the framing intact.

---

## Also in this directory

Two further independent shorts, made with the same studio approach but not
with the same materials — each is built for its own year. A third piece,
**NINE MINUTES OF HOT**, sits in `marquette/` and deliberately ignores the
house style altogether.

### PORCHLIGHT (1974)

A second, independent short made with the same studio approach — see
[`porchlight/README.md`](porchlight/README.md). **PORCHLIGHT** is a 2 min 34 s
4:3 piece about a small-town resistance two years into a polite alien
occupation, built from eleven new illustrated plates (two of them supplied as
reference frames), a 24-shot cut, a synthesised score with the occupation's
carrier baked into it, and a single narrated voice-over.

| file | what |
| --- | --- |
| `porchlight/release/porchlight_master.mp4` | 1152×864 4:3 master, 2:34 |
| `porchlight/release/porchlight_web.mp4` | 918×688 light copy |
| `porchlight/release/porchlight_soundtrack.mp3` | score + narration |
| `porchlight/PORCHLIGHT_screenplay.md` | full screenplay and feature treatment |
| `porchlight/PRODUCTION.md` | the production bible |

### NUMBER FOUR WITH A BULLET (1965)

See [`shiloh/README.md`](shiloh/README.md). A 3 min 36 s 4:3 piece: a tone-deaf
pageant runner-up breaks down on a dirt road and discovers that a hundred and
sixty acres of field corn can sing in four-part harmony. She becomes its
manager. The record goes to number four. Then it is October again.

Built from twelve new illustrated plates (one of them a translation of a
supplied reference frame), a 24-shot cut, a synthesised 1965 combo-band score
whose four-part choir *is* the corn, fourteen narration takes, and a companion
45. The print pass is four-colour offset litho — cyan, magenta, yellow and
black on rotated screens, each slipped out of register — not the screen print
of the two 1974 films.

| file | what |
| --- | --- |
| `shiloh/release/number_four_with_a_bullet_master.mp4` | 1152x864 4:3 master, 3:36 |
| `shiloh/release/number_four_with_a_bullet_web.mp4` | 912x684 light copy |
| `shiloh/release/number_four_with_a_bullet_soundtrack.mp3` | score + narration |
| `shiloh/release/HARVEST_MOON_BABY_the_Shiloh_Four_1965.mp3` | the 45, as a companion artefact |
| `shiloh/SHILOH_screenplay.md` | full screenplay and feature treatment |
| `shiloh/PRODUCTION.md` | the production bible |

### NINE MINUTES OF HOT (1976)

The odd one out. No render pipeline, no plate sequence, no print pass — a
gritty prose short set in room six of the Hotel Marquette, built from a
supplied photograph and three generated companions, read aloud over a sparse
score. It is here because it was made here, not because it belongs to the
studio method; nothing in `film/` imports from it and it imports from nothing.

| file | what |
| --- | --- |
| `marquette/NINE_MINUTES_OF_HOT.md` | the story |
| `marquette/release/nine_minutes_of_hot.mp3` | the reading, 5:49 |
| `marquette/release/nine_minutes_of_hot.mp4` | the reading as picture, 1280x720 |
| `marquette/page/` | a self-contained reading page |
