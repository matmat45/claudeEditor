# Picture: the pipeline and what each round decided

Taste rules live in `docs/picture-craft.md` (craft, every video) and the channel bible (style, per channel). This file
is the machinery and the record of what each look was.

## The pipeline: plates (since the r4 test, 2026-12-01)
Real footage and photographs carry the film. Every plate is finished in code: tone, halation, bloom, chromatic
aberration, vignette, weave, flicker, grain (`editor/finish.py`, and its GPU port `editor/gpu_finish.py`). A type layer
goes on top, then a final finish over everything. The sound is mixed alongside. One command:
`python -m editor.plates projects/<p>/picture/<name>.json --draft --gpu` (`docs/workflow.md` → 2. Picture; timings in
`docs/environment.md` → Colab).

### Plates spec (`projects/<p>/picture/<name>.json`; real example: `projects/ma-indar/picture/minute_r7.json`)
- **Top level**:
  - `t0` (where the stretch starts on the voice timeline), `duration`, `fps`, `voice`;
  - `gpu_policy` (`draft` / `render` / `model`), `final` (finish preset over everything), `fonts`;
  - `lufs` (draft −15), `end_fade`, `duck` / `music_duck` (sidechain depths), and a `why` on anything decided in a
    round.
- **`plates`**, each with `id`, `start`, `end` (stretch seconds) and a `finish` (`{preset: archive | cctv | photo |
  graphic …, set: {...}}`; `tone.gain` takes keyframes `[[t, gain], ...]`):
  - **Footage**: `src`, `from` (in-point), `speed` (0.5 = slow motion), `crop {scale, x, y}` (cover-fit and anchor),
    `sound {gain_db, lead, tail, mute, audio_from}` (the plate's own sound, J/L in seconds).
  - **Photo**: `photo`, `depth` (from `colab/depth_job.py`, Depth Anything V2), `parallax {zoom, shift, focus, dof,
    center, zc}`.
  - **Camera on the finished plate**: `push [z0, z1]` (an eased zoom), with `push_center [x, y]` (a fixed point) or
    `push_track [[x0, y0], [x1, y1]]` (the frame centre travels: a seamless pull-back); `fade_in` / `fade_out` in
    seconds.
- **`texts`** (`motion/src/plates.tsx`): `text, at, out, size, weight, align, right/left/top/bottom, shadow
  (true | 'strong'), scrim, mono, dir`. Text only for what the picture cannot say: place and date, a name and role, a
  source credit (`docs/picture-craft.md` → round 4).
- **`alerts`**: the remastered official alert card (`title, kind, date, time, body[], source, at, out, x, y, width`).
- **`counters`**: exists in the code, but **not used for this channel** (round 4: "PowerPoint ... cliche").
- **Sound**:
  - `room [{start, end, gain_db, lowpass}]` (quiet air, made in code);
  - `sfx [{kind, start, dur, gain_db}]` (for example the coded alert tone, 853 + 960 Hz);
  - `score {file, gain_db}` (the cue from `score/`, on the music bus);
  - `music [...]` (licensed tracks: retired for this channel).

### Parts
| part | where |
|---|---|
| finish presets (archive, cctv, photo, graphic …) | `editor/finish.py` (CPU), `editor/gpu_finish.py` (GPU) |
| depth maps for photos | `colab/depth_job.py` (Depth Anything V2 Small, Apache-2.0, on Colab) |
| depth parallax moves | `editor/parallax.py`, `gpu_finish.parallax_frames` |
| night maps (NASA Black Marble, public domain; graphite land, warm lights, outline in code) | `editor/nightmap.py` |
| the type layer (labels, credits, the alert card) | `motion/src/plates.tsx`, rendered by Remotion, cached by a hash of its props |
| the GPU job | `colab/render_job.py`, driven by `editor/colab_gpu.py` (warm window, watchdog) |

## Legacy: the v1 shot-kind engine (`python -m editor cut`)
Its look was **rejected whole in round 1** ("amateurish, no premium taste at all"). The code still runs. Do not start
new work from these shot kinds; they are kept as a record of what not to repeat.

### The v1 engine (`motion/`, Remotion 4, React)
A cut is data: `projects/<p>/picture/cut_vN.json`. `python -m editor cut` resolves word anchors to seconds, writes the
props, renders with Remotion (headless Chrome, `--public-dir projects/<p>/.cache`), mixes the voice with the cut's audio
clips in Python and muxes. Remotion licence: free for individuals and companies of up to 3 people (remotion.dev/license).

Shot kinds (`motion/src/shots.tsx`, `map.tsx`); each is a recipe, adapted per beat, never a stamp:
| kind | what | key fields |
|---|---|---|
| `board` | printed clippings (crops of screenshots) dropped on a dark desk; marker highlight, hand-drawn circle, underline or strike timed to words; date/place tags; a red string with a label between clippings | `items[{src, crop, w, x, y, rot, at, marks, stamp}]`, `links` |
| `photo` | full-frame photo with a slow camera move and a grade | `src, crop, cam, grade` |
| `video` | a source clip in its own time (e.g. the Ministry demo) | `src, from, cam` |
| `map` | Natural Earth countries (channel's point of view), camera in projected degrees, country fill, draw-on outline, pins with labels, expanding rings, place texts | `view{from,to}, highlight, draw, pins, rings, texts` |
| `tv` | a weather bulletin on an old screen, pulled back into a dark room | `title, ticker, zones, pull, zoom` |
| `count` | a number the voice says, with one tick per unit | `big, unit, ticks, tick0, tick1` |
| `type` | a sentence on the desk; a strike and a verdict line | `lines[{at, size, parts[{text, strike}]}]` |
| `chain` | the links of a chain, one missing and blinking | `links[{text, at, missing}]` |
Any shot can take `fadeIn`, `fadeOut`, `caption` (name tag) and `counter` (a number counting over the shot). The cut
takes `flashes` (2-frame white hits) and `fadeOut`. Camera: `cam {from:[scale, cx, cy], to:[...], ease}` with (cx, cy) the
point of the 1920×1080 content brought to the frame centre; every shot drifts slightly (deterministic "handheld").

## Ma-Indar picture v1 (round 1, 0:00–1:22): REJECTED whole
The user: "the entire thing is bad, looks amateurish, no premium taste at all, i couldn't leave any note because the entire thing was that bad, just scrap this try". Kept below as a record of what not to repeat; do not reuse this direction.

The direction that was proposed:
The user's lean: Johnny Harris ("thats what the video will dictate"). Taken from it: evidence on a desk, marker work on
documents, maps that move, numbers as events, cuts on the word. Made for this story rather than copied:
- **The alert as the visual system.** Amber (#f5b301) and red (#e0322b), the two alert tiers, are the only accents; the
  real Ma-Indar pop-up and tone are the hook's payoff ("سميتو ما إنذار") and the last image ("فثواني؟؟").
- **Time as the argument.** Dates are tagged on every clipping; "13 يوم" is counted, then drawn as a red string between
  the two headlines; years pile up for "لعقود"; the earthquake gets a date and minute.
- **Night-desk palette**: dark blue-charcoal desk, paper clippings, film grain, vignette, a slow drift on everything.
- Morocco's map is drawn from Natural Earth's **Morocco point-of-view** edition (whole territory, no internal line).
- Cut rate: 22 shots in 81.7 s (3.7 s average; 1.1 s on "الكارثة كتوقع / الناس كيتفاجؤو", 7.9 s on the Al Haouz map
  with its counter).
