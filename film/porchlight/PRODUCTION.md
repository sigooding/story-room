# PORCHLIGHT — production bible

*a Calloway County picture · 1974 · 16mm, pushed one stop · 2 min 34 s · 4:3 · 24 fps*

> They came in the spring. Not with ships. With a sound like a radio left on
> in another room.

---

## 1. The idea

**Occupation as politeness.** There is no monster in this film. There is a
coordinator who smiles because he has all day, a pharmacist who carries your
bags, a mother who says *isn't it nice* and means it. The horror is a filing
system — and it never once raises its voice.

**The seam.** The occupiers run a carrier under every radio station, warm as a
furnace hum. It stops for nine seconds every eleven minutes to retune. Inside
that seam, anyone who has been *amended* is still in there, thinking. The
resistance is not a bomb. It is sixty-one reels of a county switchboard saying
*hello, who's this, hold on.*

**The porch light.** A signal you can only read from outside, and only if you
know the rule. Trust as infrastructure. Nine porches and a radio.

**June's choice.** She does not save her mother. She makes it possible for her
mother to be heard — clearly, for one second, about a lake and a six-year-old
and the sun following the car. Then the Tone comes back. The film treats that
as a real answer and an inadequate one at the same time.

---

## 2. Cast and world

| | |
|---|---|
| **JUNE HALLORAN**, 34 | compositor. The *Calloway Courier* folded in '72; she kept the keys and an ear for what a signal is hiding. The narrator. |
| **ELI VANCE**, 61 | cell leader, thirty years a railway signalman. Keeps the lamp lit. Coughs into a handkerchief and calls it dust. |
| **DUTCH MEEKER**, 26 | *Dorothy*, but nobody has called her that since high school. Motorcycle, bolt cutters, endless patience. |
| **BEA HALLORAN**, 63 | June's mother. Amended fourteen months ago. Hums three notes, pleasantly. |
| **WALT PROSSER**, 44 | County Coordinator. Used to be sheriff. Still smiles like one. Already filed, and finds it wonderful. |
| **The cousins** | The occupiers. Listeners are small seed-pod drones: two rotors, no pilot, a body the size of a football. |

**The rule of the house.** A light on the porch means the house is still ours.
No light means stay in the car and keep driving.

Full screenplay (13 scenes + a feature expansion): `PORCHLIGHT_screenplay.md`.

---

## 3. The cut — 24 shots, 2:34

Titles and cards carry 21.5 s; the scenes carry 133 s.

| # | plate | shot | s |
|---|---|---|---|
| — | card | **main title** — a road, one porch light, two cousins in the sky | 9.5 |
| 01 | window | June at the glass with binoculars; a searchlight rakes the roofs | 8.0 |
| 02 | window | pan off her shoulder to the town and the drones over it | 4.5 |
| 03 | porch | the doorway in the rain — *a light on the porch meant the house was clean* | 6.5 |
| 04 | porch | pull back — *Eli kept the list. Nine porches and a radio.* | 5.0 |
| 05 | kitchen | Eli at the stove, Dutch eating a sandwich backwards on a chair | 6.0 |
| 06 | kitchen | *Nine porches is not a movement. It's a habit. Habits are invisible.* | 5.0 |
| 07 | mother | Bea by the window, humming; June with a cup she never drinks | 7.5 |
| 08 | mother | *That's the Tone, Mom. — I know, honey. Isn't it nice.* | 5.5 |
| 09 | courthouse | Walt Prosser at a card table: *you'd be a help to us* | 6.5 |
| 10 | courthouse | *And who files you, Walt? — I'm already filed. It's wonderful.* | 5.0 |
| 11 | barn | the 40-watt set open on the bench; Dutch and a soldering iron | 6.0 |
| 12 | barn | *it stops for nine seconds every eleven minutes* | 7.5 |
| 13 | tower | rain, chain-link, a red beacon; the county notice | 6.0 |
| 14 | tower | close: **CORRECTION DAY — SATURDAY. VOLUNTARY. EVERYONE.** | 4.5 |
| 15 | porches | the town from above; the seam; the county heard in it | 6.0 |
| 16 | porches | *the way we sounded when we weren't careful* | 5.0 |
| 17 | listener | the drone hovering over a wet road, its cone hunting | 7.0 |
| 18 | listener | *They don't kill. They amend.* | 4.0 |
| 19 | window | the signal drops; static blooms over the town | 5.0 |
| 20 | porches | one porch light answers | 3.0 |
| 21 | porches | another | 3.0 |
| 22 | porches | and another — a dog starts, somebody laughs | 3.5 |
| 23 | window | *The cousins are listening. Good.* | 4.0 |
| 24 | door | the doorway again, wide, with air around it — *so are we* | 9.0 |
| — | card | **epilogue** — *Somebody has to keep it lit.* | 12.0 |

---

## 4. Picture

**Plates.** Eleven illustrated 4:3 plates, generated to one locked style and
checked for identity: avocado walls, mustard light, rust accents, heavy ink.
`art/plate_01_window` and `art/plate_02_porch_rain` were generated from the
supplied reference frame (`art/ref_window_illustration.jpg`); the closing plate
(`art/plate_03_door.jpg`) *is* the second supplied frame, re-printed and moved.

**Rostrum camera.** `phfilm.camera_frame` treats each plate as a sheet: a slow
push, a pull, a lateral pan, or a nervous handheld drift for the scenes where
June is losing her grip on the room. Every move is eased; every frame also gets
a 0.35 px lens soften so the art breathes like photographed cel.

**Light.** `atmos.py` owns the lamps: a bulb with a live filament and two
deterministic dips a minute, a warm porch cone, the listener's cold hunting
cone, the tower beacon, searchlight bands crossing the sky, and the four small
porch lights that answer the broadcast on cue.

**Weather.** Rain is drawn as short printed dashes with analytic motion — it
scrolls, it never loops, and it is confined to the region where rain is
actually falling (out in the yard, not across the parlour).

**Print pass.** Every frame: channel misregistration, a 44-lpi dot screen, press
blotches, two octaves of animated grain, sub-pixel gate weave, photochemical
flicker, a warm-toe/cool-shoulder push, dust, and the occasional gate hair.

**Cards.** `phfilm.title_card` prints the main title in Shrikhand over a flat
1970s sunset with a road going away and a single porch light — the whole film in
one dot — revealed by pulling the type down through a mask like an optical
printer. `end_card` is one lamp on a black field, and the line that closes it.

---

## 5. Sound

`score.py` synthesises the whole thing at 44.1 kHz stereo:

- **The occupation**, 36 dB under everything: a 57 Hz carrier with a slow beat
  and, every eleven minutes, a nine-second seam. It is in the music, not beside it.
- **Ensemble** — two detuned polysynth pads, a breathy flute lead with delayed
  vibrato, a celesta for the small human details, a sine bass.
- **Score map** — D major opens and closes the film. The kitchen is G; the mother
  is the simplest thing in it (F–C–A, one held lead note). The courthouse goes
  flat and official (D-flat, with a raised fourth that never resolves). The
  listener has no music at all, only pressure and rain. The four porch lights
  are four celesta chimes rising A–C#–E–A.
- **Wear** — tape wow and flutter, gate clicks on every cut, hiss, projector hum,
  an optical top-end roll-off, and a 2.6 s fade to nothing.
- **Level** — the bed runs through a slow upward-only AGC (max +9.5 dB) so a
  sparse pad never sits 15 dB under the next shot, then ducks under the voice.
  Delivered mix: mean −21.5 dBFS, peak −0.4 dBFS, narration ~8 dB over the bed.

**Narration.** A registered voice reads ten voice-over beats. Each take is
trimmed, levelled, and passed through a 1974 radio chain: band-limited to
70 Hz–6 kHz, a presence lift at 2.1 kHz, a whisper of wow, a small wooden room,
print-through. Long takes are fitted so they end inside the shot they belong to;
short ones are allowed to run across the cut (the last line lands over the
closing doorway and the first frames of the epilogue).

---

## 6. Honest limits

- **Limited animation, deliberately.** Figures move by camera, light and weather,
  not by cel replacement. No walk cycles, no lip-sync. That is the 70s TV
  convention being imitated, not a claim of character animation.
- **Generated plates.** Identity is held by reference images and repeated
  prompting; a few details drift between plates (the mother's cardigan pattern,
  the kitchen's fridge). One plate (`10_courthouse`) came back with sign text
  that doesn't match the script's sign; the caption carries the line instead.
- **Two plates are not in the final cut.** `09_dawn` was made but the ending was
  re-cut to close on the supplied doorway frame; it belongs in the feature.
- **The feature does not exist.** Act structure and ~104-minute shape are
  documented in the screenplay; only the short is rendered.
- **This is not a 1974 artefact.** The grain, wobble and misregistration are
  generated. Nothing here claims to be an archival print.
- **One voice.** All ten narration beats are a single registered voice; the
  on-screen company are not voiced.
