# Workflow

The path from a script and a take to a published video. Every step that changes what the user sees or hears ends with a
review round; every step ends with a **checkpoint**, so any session (any agent, any machine) can continue from it.
Commands run from the repo root; `<p>` is the project folder.

## Checkpoints (how work survives a lost session)
After every step: update `projects/<p>/project.json → status` (`stage`, `next`, `updated`), add a row to the history
table in `projects/<p>/README.md`, commit, push, and merge into `main` through a pull request (the agent does this; the
user never handles GitHub). Renders and downloads are caches: a new machine rebuilds them from
the decisions in git plus the sources in Drive (`setup.sh`, then the step's commands). `python -m editor status` reads
the checkpoints.

## Versions, takes and undo
- **Every version is kept, never overwritten.** Decisions are files per version (`edits/edits_vN.json` for the voice,
  `picture/<name>_rN.json` for the picture), renders carry the version in their name (`voice_vN.wav`), previews go to a
  versioned folder in Drive (`versions/<what>_vN/` in the project's output folder). Alternatives for a blind test are takes side by side (`A`, `B`, with a key file).
- **Git is the undo.** Every step is a commit: any decision, rule or code change can be compared with or rolled back to
  an earlier one (`git log`, `git diff`, `git revert`, or rebuild an older version from its decision file). Renders are
  deterministic (lesson 14), so an old version re-renders identically.
- **Approved versions get a restore point**: the commit id in `project.json → restore_points`
  (`{"name": "voice-v9", "commit": "<sha>", "what": "..."}`). Restore with `git checkout <sha> -- projects/<p>` or
  re-render from that version's decision file. (Git tags would be the usual tool, but the Claude cloud proxy refuses tag
  pushes and the API's tag endpoints: lesson 34.)
- **Debugging** starts from the logs each step writes and a diff with the last good version; the fix goes in the code,
  the mistake in `docs/lessons.md`.

## 0. Channel and project
- The project belongs to a channel (`project.json → channel`; `null` until the user names one, which means
  `channels/_default/`). Read the channel bible before any creative decision.
- `projects/<p>/project.json`: title, channel, sources, Drive folders, desks, status (template: ma-indar's).

## 1. Voice (`pacer`; knowledge in `docs/voice/`)
1. **Intake** (skill `voiceover-intake`): the take (WAV after RVC), the directed TTS script (.md), the Gemini
   transcription export (.json), handed over in the Drive inbox or by link. `python -m editor.studio_layout project <p>
   --channel <c> <items>` makes the video's folders and files them; then `python -m pacer fetch <p>`; `python -m pacer
   transcript <p>`.
2. **Analysis**: `pacer analyze` (pause map), `pacer align` (forced alignment, ~3 min per 10 min on CPU; required before
   any cleaning or cutting). Report pause statistics, scene breaks vs sentence pauses, blocks whose directed slowdown
   did not happen, places with no gap.
3. **Cleaning**: `pacer prepare` (clicks, pause cleaning; inhales removed by default). Thresholds: `docs/voice/treatment.md`.
4. **Paceout**: `pacer inventory`, then `projects/<p>/edits/edits_vN.json` following `docs/voice/pacing.md` and the
   channel bible (contrast, scene turns 2.5–4 s, setup → beat → punch; every entry with `where` and `why`). Words that
   run together: ask for the TTS line again with a comma (`docs/voice/upstream.md`).
5. **Render, treat, check**: `pacer render <p> --edits edits/edits_vN.json --ver vN`, `pacer chain <p> --ver vN`,
   `pacer check <p> --ver vN`. A guard failure means an edit would cut a word: fix the edit, never bypass.
6. **Round** (skill `voice-review-round`, audio desk): too long ≈ −0.3 s (−25 % past 2 s), too short ≈ +0.4 s.
7. **Sign-off → voice session** (skill `session-export`): `pacer session <p> --ver vN` → `projects/<p>/session/`: every
   word, pause, scene and music room on the output timeline (`docs/voice/session-package.md`). It is the picture
   stage's input.

## 2. Picture (`editor/plates.py`; knowledge in `docs/picture.md`, rules in `docs/picture-craft.md`)
Order of work, chosen 2026-12-01 (the user: "chose best practices ... the order of making visuals or scoring first"):
**picture first, cut to the signed-off voice, with the sound designed alongside** (the real sound of the footage, the
room, effects; and a draft score from the first full draft, because the user feels pacing with music: video round 3,
"add music score, just initial draft so I get the feel of pacing"). Work in stretches of about a minute, with a desk round each. Builds
are 960×540 drafts until the user approves a direction; then 1080p. Speed (`docs/speed.md`): frames drawn in code go
through `python -m editor.engine` (profiled, a time budget, the farm, only changed chunks), whatever the project draws.
0. **The video's direction**, before its first picture (`docs/direction.md` → each video's direction): the angle, the
   world, the motion language, the moves palette, the pacing arc, the sound world and the signature moments, in
   `projects/<p>/direction.md`; shown as two or three directions (stills or a short proof, blind when close), or one
   when the client chose a look. The topic dictates the style; no channel has a fixed look.
1. **Brief** (`AGENTS.md`, rule 8) for the stretch and each section: the feeling, the one picture idea, text only where
   the picture cannot speak, the sound's role, the direction and the Don'ts that apply, three treatments for every move.
   Then `python -m editor improve --for build`, and the library by *function* (`craft.*`, drill techniques).
2. **Sources**: the research folder first, then archives and stock (`docs/environment.md` → assets; lesson 35). YouTube
   and tedious searches go to Antigravity (the user, 2026-12-01). Institutional material is remastered, never shown
   as is (lesson 43). Every asset goes in `picture/assets.json` with source, licence and credit.
3. **Spec** `projects/<p>/picture/<name>.json`: plates (footage cut, speed, cover-fit, finish preset, the plate's own
   sound with J/L offsets; photos with depth), the moves (an engine with `editor/moves.py`: camera, eases, motion blur,
   push-throughs; a fade only with its reason), texts and cards (type layer), beds, effects, score (`docs/picture.md`).
   Every change carries a `why` ("round K: …").
4. **Build**: `python -m editor.plates projects/<p>/picture/<name>.json --draft --gpu`.
   - Colab is asked for a T4 or L4 from the first second; this machine's CPU races it, and the first finished wins
     (`docs/environment.md` → Colab). Its progress lines every 30 s show a stall within a minute.
   - About 2 min a minute of picture. The type layer draws each text once and only the frames where something moves
     (`editor/typelayer.py`: ~26 s a minute instead of ~4 min, 2026-12-04), kept by its content. A change to the look
     alone re-runs only the finish (`finish_only`, ~40 s a scene). Each build logs its time to
     `improve/ledger.jsonl` and leaves a build stamp the desk shows the user.
   - Then `python -m editor qc <video> --project <p> --spec <spec> --changed <ranges>` (about 10 s): length, black or
     frozen stretches, silence, loudness, the stock tells, ONE contact sheet of what changed. **Watch it back** once, as
     the client will (`docs/direction.md` → the loop, step 6): the sheet, a strip of each transition, the first 20 s;
     fix the three weakest moments and every tell you cannot justify. No frame-by-frame fault-hunting (lesson 59).
   - A Hydrogen QA pass (`editor/agy_research.py`) is a screen, not a judge: verify each claim on the frame
     (lesson 43). Never for listening: no model judges music or sound; the user's ears do (lesson 61).
5. **Round** (skill `video-review-round`, video desk): notes, drawn marks, shot ratings. Then `learn-from-feedback`,
   and the retro (`docs/improve.md`).

## 3. Sound, with the picture
- **Score**: composed in code to the cut (`score/`, `docs/sound/scoring-in-code.md`):
  - sections on a tempo map, so cuts land on beats;
  - one motif developed through the story;
  - recorded instruments (VSCO 2 CE, Salamander), for Tarik Dante in a modern palette made from them (`score/modern.py`);
  - a score-only round: levelled with `python -m score.fader`, mixed under the finished picture (`--reuse-picture`);
  - rendered where the libraries are (from a cloud session, the Studio: `docs/sound/scoring-in-code.md`).
- **Not used:** stock tracks (retired in round 4: "off and abrupt"), AI music (not for now), the synthesised sketches.
- **Sound design**: each plate's own sound (J/L), quiet room beds, designed effects (`sfx`). Drops are short and
  earned by a build; no dead air (lesson 44).
- **In the spec**: `score: {file, gain_db}` rides the music bus with a gentle duck (`music_duck`); everything else
  rides a sidechain bus under the voice (`duck`).

## 4. Mix and master
- **The voice** is as delivered (−19.4 LUFS); everything else ducks under it.
- **Drafts** are normalised to −15 LUFS (`lufs` in the spec).
- **Final:** −14 LUFS integrated, −1 dBTP (YouTube). Under narration the score sits about 18–25 dB below the voice.
  Check the 1.5–4 kHz pocket (`docs/picture-craft.md` → sound under the voice).

## 5. Delivery, learning and close-out
Final render and project archive to the Drive output folder (ids in `project.json`). On "finish the project": `python -m editor close <p>`:
the retro drafted from the ledger, `learn-from-feedback` over the whole project (what became a rule, which reusables
were promoted or retired, what the bible gained), the claim released, what the Studio and Drive hold listed (Drive is
trashed only on the user's yes), the status set to done. A deep review follows (`status` says so).
