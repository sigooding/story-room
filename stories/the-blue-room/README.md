# THE BLUE ROOM

*a short story in fifteen exhibits · Kettle River, Nevada · 1974*

> There was a blue room in a motor court outside Kettle River, and in the county
> book it says a woman died in it at four o'clock in the morning. The book is
> wrong about the hour, the name, and the woman. I know, because I keep the book.

**6,100 words.** A life-insurance investigator works a $25,000 claim on a
drowned photographer, and finds that the county has buried the wrong woman
under the right woman's name — and that the woman who made the county's
arithmetic work is still sitting in the same booth at the Nugget Café, wearing
the coat that is supposed to be in an evidence locker in Carson City.

---

## What is in this folder

| | |
|---|---|
| `story/THE_BLUE_ROOM.md` | the story, in full, as an insurance claim file |
| `web/index.html` | the reading edition: designed page, photographs, and a tape |
| `web/the_blue_room.mp3` | the whole file read aloud, 3 min 25 s, over an original score |
| `web/vera_statement.mp3` | her statement alone, on the same tape |
| `art/plates/` | the exhibit photographs, full size |
| `art/sheets/` | identity sheets for Vera Lyle, Marla Kay, Ray Figg |
| `art/refs/` | the two supplied frames, and the crops used as identity references |
| `audio/raw/` | the seven voice takes, straight from the synthesiser |
| `audio/mix.py` | the score and the mix — synthesised, reproducible |
| `serve.py` | a range-capable static server for the page |

## Reading it

```bash
cd stories/the-blue-room
python3 serve.py            # http://0.0.0.0:8010
```

The page is one static file plus images, fonts and MP3s. It also opens
directly from disk in most browsers (`web/index.html`), though **the tape's
seek bar needs the server** — `file://` will not answer a byte range.
`python3 mix.py` rebuilds the audio from `audio/raw/` if you have numpy;
ffmpeg comes from `imageio-ffmpeg`.

## The voices

Two voices, registered in this session and used only here:

| | | |
|---|---|---|
| **Ray Figg**, investigator | register 02 | dry, close, a small plaster room, 4% tape wobble |
| **Vera Lyle**, the dead woman | register 03 | a cassette in a drawer: 330 Hz–3.3 kHz, warped, distant |

The mix is built so the words sit 3–10 dB over the bed. The bed is Dm shifting
to a C# diminished hinge at 2:22, a 55 Hz mains drone two floors down, tape
hiss, rain on the café glass, and six 16 mm gate clicks on the section breaks.

## The photographs

Nineteen images. The two supplied frames are the anchors: the woman in the
bathroom is **Exhibit A** and the woman in the booth is **Exhibit B**, and the
entire plot is the difference between them. Everything else is staged around
those two — the motor court, Voss at his counter, Cal Pruitt at his table, the
county ledger, the eleven retouched photographs in a shoebox, the room above
the shoe repair, the county burial.

Identity is held by three reference sheets and one rule: **the family must be
unmistakable, the woman must be specific.** Vera carries the pale scar through
the left eyebrow, the mole low on the right cheek, the nickel-sized burn on the
back of the left hand, and the thin gold ring on the little finger of the
*right* hand. Marla shares the hair, jaw, mouth and mole, and carries none of
the damage — no scar, no burn, a gold band on the *left* hand, no coat. Ray
Figg carries the broken nose and the folder.

The page's **Continuity** section states these rules and shows the three
sheets, so the standard is visible rather than implied. Where a plate still
drifts — the calendar on Voss's wall says Kansas — the caption says so rather
than letting the story pretend otherwise.

## Limits, honestly

- **The photographs are generated.** They are staged to the file's descriptions
  and held together by reference sheets used as image references, not by a
  photographic shoot. The identity-critical frames (the two anchors, Vera's
  sheet, Exhibit B, Marla's sheet and her booth) were re-shot against those
  sheets until the faces held. Props and signage still drift in the minor
  plates; the captions name the drift.
- **The voices are synthetic.** Both are registered TTS voices, processed to
  sound like 1974 tape. They are not actors and they do not perform; they read.
- **The score is synthesised.** No live instruments, no samples, no loops.
- **The county is invented.** Kettle River, Kettle County, the Blue Room Motor
  Court, Northgate Mutual Life and every person named here are fiction. The
  form is regular on its face. It is wrong in ten places.

---

*Somebody has to keep the book.*
