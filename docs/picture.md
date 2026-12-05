# Picture: the pipeline and what each round decided

Taste: `docs/picture-craft.md` (craft) and the channel bible (style). This file: the machinery and what each look was.

## The pipeline: plates (since the r4 test, 2026-12-01)
Real footage and photographs carry the film, each plate finished in code (`editor/finish.py`, GPU `editor/gpu_finish.py`);
a type layer on top, a final finish over everything, the sound mixed alongside. One command:
`python -m editor.plates projects/<p>/picture/<name>.json --draft --gpu` (`docs/workflow.md` → 2. Picture; timings in
`docs/environment.md` → Colab). A spec that changes only sound (score, room, sfx, levels): `--reuse-picture <spec>`
mixes it under that spec's finished picture in seconds, and refuses when any picture key differs.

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
    seconds, each with its reason (a real move: an engine with `editor/moves.py`, `docs/direction.md`).
  - **Joins**: a fade between plates is a dissolve; shots whose joins matter go through an engine with a JOINS table
    (cut, whip, push; a reason each): `projects/ma-indar/picture/r18_opening.py`, world beats `r18_beats.py`.
- **`texts`** (`motion/src/plates.tsx`): `text, at, out, size, weight, align, right/left/top/bottom, shadow
  (true | 'strong'), scrim, mono, dir`. Text only for what the picture cannot say: place and date, a name and role, a
  source credit (`docs/picture-craft.md` → round 4).
- **`alerts`**: the remastered official alert card (`title, kind, date, time, body[], source, at, out, x, y, width`);
  `counters` exist in the code but are **not used for this channel** (round 4: "PowerPoint ... cliche").
- **Sound**:
  - `room [{start, end, gain_db, lowpass}]` (quiet air, made in code);
  - `sfx [{kind, start, dur, gain_db}]`: the alert tone, or a move's designed sound `{kind: air|rise|hit|glint, at}`
    placed by its peak at the cut, about 10 dB under the voice (`editor/sfx.py`; round 18: 20-25 dB under was inaudible);
  - `score {file, gain_db}` (the cue from `score/`, on the music bus; licensed `music [...]`: retired for this channel).

### Parts
| part | where |
|---|---|
| finish presets (archive, cctv, photo, graphic …) | `editor/finish.py` (CPU), `editor/gpu_finish.py` (GPU) |
| depth maps for photos | `colab/depth_job.py` (Depth Anything V2 Small, Apache-2.0, on Colab); one photo on the CPU: `python -m editor.depth PHOTO OUT.png` (seconds) |
| depth parallax moves | `editor/parallax.py`, `gpu_finish.parallax_frames` |
| a still into motion with strong models (people, rooms) | `python -m editor.still_motion <p> <params.json>`: Apple's SHARP (3D Gaussians, a real camera path) and layers (BiRefNet, LaMa, Depth Anything V2 Large) on Colab GPUs; the shot made from them in code (`projects/ma-indar/picture/r9_shots.py`); picked over one-layer parallax for a person (round 9) |
| relief maps on a globe (Natural Earth rasters, public domain; one country lifted, signal rings; the night maps it replaced were "too dark and not clear", round 5) | `editor/reliefmap.py` (`python -m editor kit <p>` fetches the rasters) |
| the type layer (labels, credits, the alert card) | `motion/src/plates.tsx`; Remotion draws only what moves, each text once at rest (`editor/typelayer.py`); cached by a hash of its props |
| the GPU job | `colab/render_job.py`, driven by `editor/colab_gpu.py` (asked for at once, T4 or L4; raced by this machine's CPU: `plates.race`; warm window, watchdog); the build stamp beside the video (`<video>.build.json`) |

Before a build, `editor.plates` checks that every file the spec names exists and stops with the list and the fix
(`python -m editor kit <p>`), before any machine starts. A plate already finished elsewhere (`picture/r8_shots.py`)
takes `"finish": {"preset": "none"}`: the spec's `final` grain and vignette then apply once, over the whole minute.

### A whole video (since Ma-Indar round 15; lessons 66, 68)
A visual spine, not a clip per sentence: footage full frame, entering through its place on the map when the place
matters; clean stages for diagrams and timelines; the map only for places, never zoomed past its source; the `clean`
final finish (no grain). Machinery: `picture/r15_world.py` (beats: `r17_beats.py`), an `editor/engine.py` engine;
scenes build alone and `python -m editor.join OUT PARTS…` joins them, sound levelled once.

## History
Records of what was tried. Not instructions: paths and commands here may no longer exist.

### The v1 shot-kind engine: retired 2026-12-02
Round 1 used a Remotion engine of shot kinds (board, photo, video, map, tv, count, type, chain; `python -m editor cut`,
`picture/cut_vN.json` with word anchors). Its look was rejected whole ("amateurish, no premium taste at all") and the
plates pipeline replaced it in round 4. Its code (`editor/cut.py`, `motion/src/shots.tsx`, `map.tsx`, `lib.tsx`) was
removed on 2026-12-02 so that there is one current way to build a picture (`docs/health.md` → the shape rules); it is in
git history up to commit 04db85d. The library keeps its retired entries with the reasons.

### Ma-Indar picture v1 (round 1, 0:00–1:22): REJECTED whole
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
