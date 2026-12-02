# Session package (pacer-session/1)

This folder is the voice stage's output: the picture and sound stages build on it. It is **not** a rendered file: it
is the project. Every decision is data you can change, and the code in this repository re-renders the audio from it.
Rendered audio (`previews` in `session.json`, in Google Drive) is only a preview and is always regenerable.

## Timeline

All times in `timeline/` are seconds on the **output timeline** (the paced voice, 48 kHz preview). `timemap.json` maps
between the original take (source) and the output.

| file | what it gives you | typical use in the edit |
|---|---|---|
| `timeline/words.json` | every spoken word: block, scene, punctuation, source and output start/end | subtitles, word-accurate cuts, syncing visuals to a word |
| `timeline/markers.json` → `scenes`, `blocks` | chapter and paragraph spans (with the TTS direction of each block) | sequence structure, title cards |
| `markers.json` → `sentences` | sentence spans with text | b-roll changes on sentence boundaries |
| `markers.json` → `pauses` | every pause ≥ 0.25 s with its role: `scene_break`, `block_break`, `sentence`, `comma`, `phrase` | where visuals can breathe, where to land a cut |
| `markers.json` → `music_room` | the scene breaks deliberately left 2.5–4 s long for the score | music swells, title cards, transitions |
| `markers.json` → `decisions` | each pacing decision (beat opened, scene break, tightened, slowed, removed) with its reason | understanding why a pause exists before changing it |
| `voice/edits.json` | the pacing decisions themselves | change a pause length, add a beat, cut a section |
| `voice/clean_zones.json`, `voice/declick.json` | what was silenced (inhales, ticks, buzz) and repaired | rarely needed |
| `voice/chain.json` | voice chain settings (EQ, de-ess, compression, saturation, room tone) | tone changes for the final mix |
| `music/`, `sfx/` | score and sound design (step 2 onward) | |

## Changing something and re-rendering

1. Edit `projects/<project>/edits/edits_<new>.json` (copy the current one). Examples:
   - a pause: find it in `markers.json` → `decisions` (or `pauses`), change `target` (seconds) in the matching `{"gap": id}` entry;
   - a new beat where there is no pause yet: add `{"at": <source time>, "target": <s>, "confirmed": true}`; source time from
     `words.json` (`src`) at the word boundary. If the two words run together, add `"fade": 0.03`;
   - remove a section: `"cut": [{"from_gap": a, "to_gap": b, "target": <pause left>}]`.
2. Run, from the repository root:
   ```
   python -m pacer fetch <project>        # once per machine: source take from Drive
   python -m pacer prepare <project>      # once per machine: cleaning (deterministic)
   python -m pacer render <project> --edits edits/edits_<new>.json --ver <new>
   python -m pacer chain  <project> --ver <new>
   python -m pacer check  <project> --ver <new>   # word integrity, clicks, loudness
   python -m pacer session <project> --ver <new>  # refresh this package
   ```
3. The renderer refuses edits that would cut inside a word (word guard); renders are deterministic.

## Rules the edit should respect (from the review history)

- Never cut inside a word. Word timings in `words.json` are forced-aligned to ~20 ms.
- The long scene breaks are for music; do not tighten them before the score is in.
- The voice has no inhales on purpose (the user's choice). Do not add breath sounds.
