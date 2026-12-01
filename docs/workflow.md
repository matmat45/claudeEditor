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
- **Every version is kept, never overwritten.** Decisions are files per version (`edits/edits_vN.json`, later
  `cuts/cut_vN.json`), renders carry the version in their name (`voice_vN.wav`), previews go to a versioned folder in
  Drive (`output/…_vN/`). Alternatives for a blind test are takes side by side (`A`, `B`, with a key file).
- **Git is the undo.** Every step is a commit: any decision, rule or code change can be compared with or rolled back to
  an earlier one (`git log`, `git diff`, `git revert`, or rebuild an older version from its decision file). Renders are
  deterministic (lesson 14), so an old version re-renders identically.
- **Approved versions get a restore point**: the commit id in `project.json → restore_points`
  (`{"name": "voice-v9", "commit": "<sha>", "what": "..."}`). Restore with `git checkout <sha> -- projects/<p>` or
  re-render from that version's decision file. (Git tags would be the usual tool, but the Claude cloud proxy refuses tag
  pushes and the API's tag endpoints: lesson 34.)
- **Debugging** starts from the logs each step writes (render logs, desk exports, `editor marks` output) and a diff with
  the last good version; the fix goes in the code, the mistake in `docs/lessons.md`.

## 0. Channel and project
- The project belongs to a channel (`project.json → channel`; `null` until the user names one, which means
  `channels/_default/`). Read the channel bible before any creative decision.
- `projects/<p>/project.json`: title, channel, sources (Drive ids), Drive input/output folders, desks, status.
  Template: `projects/ma-indar/project.json`.

## 1. Voice (`pacer`; knowledge in `docs/voice/`)
1. **Intake** (skill `voiceover-intake`): the take (WAV after RVC), the directed TTS script (.md), the Gemini
   transcription export (.json). `python -m pacer fetch <p>`; `python -m pacer transcript <p>`.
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
   stage's input. Without a score it carries `music/BRIEF.md` (spotting map, rejected directions, mix numbers).

## 2. Picture (`editor cut`, engine in `motion/`; knowledge in `docs/picture.md`)
Order of work, chosen 2026-12-01 (the user: "chose best practices ... the order of making visuals or scoring first"):
**picture first, cut to the signed-off voice; then sound on the approved picture** (music spotting, then atmospheres
and effects, then the mix). Diegetic sounds that are part of the story (Ma-Indar: the real alert tone) ride with the
picture from round 1. Work in short stretches (about a minute) with a desk round each, not the whole video at once.
1. **Shot plan from the voice session** (`projects/<p>/picture/cut_vN.json`): one shot per beat, every time anchored to
   a word of the voice (`"w12"`, `"w12e+0.3"`), each with its `beat` (what the narration says) and its source. Read the
   channel bible, the research folder (the user's `YouTube Research/<project>/`: brief, script, shot list, asset log,
   screenshots) and the library first; vary per topic (anti-template rule).
2. **Sources**: the research folder first, then archives and stock (`docs/environment.md` → assets; lesson 35), then
   code-made graphics (maps, numbers, diagrams, type). Every asset in `picture/assets.json` with source, licence and
   credit; `python -m editor kit <p>` fetches them and the engine's fonts, map data and textures on any machine.
3. **Render**: `python -m editor checkmarks <p> --ver vN` (highlight boxes on their crops), a 0.5-scale draft to check
   frames (`--scale 0.5`, ~2.5 min per 80 s here), then `python -m editor cut <p> --ver vN` (720p, voice + clips mixed,
   muxed; ~4 min per 80 s on 4 cores). Renders are caches; the full render goes to Drive `versions/picture_vN/`.
4. **Rounds** (skill `video-review-round`, video desk): shot list from the cut, words, scenes; notes and drawn marks.

## 3. Sound, with the picture
Score, atmospheres and SFX are spotted against the cut, not before it (lesson 27). Start from the project's
`music/BRIEF.md` and `docs/sound/score-attempts-2026.md` (what was rejected and why: synthesised-from-scratch music,
constant beds, frantic stops, drones, orchestral library, busy beats under the voice). Professionally produced material,
edited and mixed in code; rounds on the video desk (the picture plays with the sound).

## 4. Mix and master
Voice as delivered (−19.4 LUFS) under the picture; music 20–25 dB under the voice while it speaks; final −14 LUFS
integrated, −1 dBTP (YouTube). Numbers that measured well: `music/BRIEF.md` → mix.

## 5. Delivery and learning
Final render and project archive to the Drive output folder (ids in `project.json`). Run `learn-from-feedback` over the
whole project: what became a rule, which reusables were promoted or retired, what the channel bible gained.
