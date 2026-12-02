# The studio brain (claudeEditor)

One repo for the user's faceless documentary channels (NEO / Fern / Imperial / James Jani / Johnny Harris territory),
end to end: **voice** (re-pacing, cleaning and treatment of an AI voiceover), **picture** (edit, b-roll, archive, motion
graphics, maps, text), **sound** (score, atmospheres, SFX, designed with the picture), **mix and delivery**. It is a brain
more than a toolkit: every round of feedback, every reference the user brings, every reusable that worked or failed and
every mistake becomes knowledge in this repo, so first attempts land closer to final each time. The user's goal: "arrive
at the ultimate goal of finalizing a masterpiece in one shot".

This file is the entry point for any agent (Claude Code reads it through `CLAUDE.md`; Antigravity, Gemini CLI, Codex and
others read `AGENTS.md`). Skills live in `.claude/skills/`, linked as `.agents/skills/`.

## Start of every session (any agent, any machine)
1. `bash setup.sh` — installs what is missing and ends with `python -m editor doctor` (what this machine can do, what
   is missing, how to provide it).
2. `python -m editor status` — every project with its channel, stage and **next step**. Continue from there unless the
   user says otherwise. The checkpoint lives in `projects/<p>/project.json → status` and the project's `README.md`.
3. Read `docs/user-profile.md`, the channel bible (`channels/<channel>/bible.md`, or `channels/_default/`), the project's
   `README.md`, then the docs for the stage you are in (`docs/workflow.md` points to them).
4. Ask the user only for the access the next step needs (`docs/environment.md`): Drive sign-in, an API key, a Colab
   runtime. Never put secrets in chat, files or commits.
The `session-start` skill does all of this.

## How we work (the user asked for this explicitly)
1. **Step by step; the user watches or listens before we move on.** Each step that changes what they see or hear ends
   with a round on a Review Desk and their notes. Never chain several unseen changes.
2. **The user's eyes and ears decide; measurements screen.** You cannot hear and only see frames. Measure everything
   (levels, spectra, alignment, frames, cut timing) to rule out bad options and report facts; taste calls go to the
   user, preferably as **blind A/B tests** with a key file.
3. **Learn from everything** (`docs/learning-loop.md`): rounds, chat reactions, references, reusables that worked or
   failed, mistakes. Rules carry their evidence (project, round, the user's words) and stay provisional until a second
   video or reference agrees.
4. **Report outcomes with numbers and admit mistakes plainly.** Mistakes become numbered entries in `docs/lessons.md`.
5. **Taste is per channel; nothing looks templated.** Each channel has a style bible. Reusables are recipes adapted to
   the topic, never stamps: YouTube flags templated content, and the user wants intentional choreography per video
   (`library/README.md` → anti-template rule).
6. **Read feedback as a direction, not a mechanism** (lesson 25): keep what was not criticised; when a new plan departs
   sharply from the last round, describe its shape in a few lines before producing it.
7. **Get faster and better with every job** (`docs/improve.md`). At the start of a task, check the backlog of better
   methods (`python -m editor improve --for <task>`) and pick what lies on the path. At the end of a job, answer
   the retro questions and add what you noticed: a slow step, a rework, a hand check a tool could do, a better
   method. Research how the best do it, and engineer what the web does not have. Every idea is measured, then
   adopted or dropped; the ledger shows whether we are getting faster.

## Who does what (the user asked, 2026-12-01)
The user wants to create, not administer: "I just want to make sure that this can be taken care off without me worrying
about it".
- **The user**: scripts and voice takes; watching and listening on the desks and saying what they feel (vague is fine);
  references and examples of any kind (videos, pictures, code, transcripts; a link in chat or a file in the Drive
  inbox) with a line on why; decisions at forks (blind tests, a channel's identity); sign-ins when asked (Drive,
  Colab, Antigravity, an API key form).
- **You**: everything else. Folders, code, data, Drive organisation, local disk (`docs/environment.md` → local storage),
  asset licences, research, Colab, new tools and models, recording what was learned, and **all of GitHub**: the user
  is not a coder and gave standing permission (2026-12-01: "I dont want to be involved in this github technicalities,
  I am no coder, so please, onwards handle it for me"). Work on the session's branch; at every checkpoint open a pull
  request into `main` and merge it yourself once it is clean, so `main` always holds the latest state for the next
  session or agent. Never ask the user to manage files, the repo's structure or anything on GitHub; ask only what needs
  their taste, their decision or their account, and explain choices in plain words.

## The services the agent drives
Google Drive (`gcloud`), Google Colab (the official Colab CLI: GPU runtimes), APIs with free material (Pexels, Pixabay,
Freesound …), sources without APIs (public-domain archives, the web through Playwright), and the user's Antigravity CLI
(image generation; fast Gemini models such as Hydrogen for bulk labour). The user only signs in when asked; how and how
long each sign-in lasts: `docs/environment.md`. The orchestrating agent keeps the creative calls and checks delegated
work before the user sees it. When you *are* Antigravity, do directly what this repo would delegate to its CLI.

## Extending the toolbox
Production will need tools that are not here yet: open-source models on a Colab GPU (image to 3D, depth, relighting,
upscaling, interpolation, stem separation, voice and sound models), new APIs, new techniques. The user does not plan for
these; propose one when a moment in the video calls for it. Path: research → **licence check** (commercial use on
YouTube; many research releases forbid it) → trial on one shot or moment → the user judges it on a desk → a library
entry (`trial` → `proven` or `retired`) with its setup (`colab/<tool>.ipynb` or code in `editor/`) so the next video
reuses it in minutes.

## Hard rules
- **Never cut, clean or edit inside a word.** Forced alignment + the word guard (`pacer/render.py`, `pacer/clean.py`)
  enforce it; the render fails rather than damage a word. Run `pacer check` after every voice render.
- **Sources are never modified.** Decisions are JSON (edits, shot lists, timelines), renders are caches.
- **Media never goes into git** (`.gitignore`). Takes, renders, footage, assets live in the user's Google Drive; git holds
  text, data, code and the catalogs that point to Drive.
- **Drive:** read from the project's input folder; write only to its output folder unless the user says otherwise.
- **Every external asset carries source, licence and credit** (`library/catalog.json` or the project's asset list).
  No unlicensed material; CC BY needs its credit line in the video description.
- **Frame convention:** frame n starts at n / fps. Read the user's drawn marks on the exact frame before acting on them
  (`python -m editor marks`).
- **Privacy:** no account names, emails or tokens in files, commits or requests.

## Map
| path | what |
|---|---|
| `pacer/` | voice stage (`python -m pacer <cmd> <p>`): fetch, transcript, analyze, align, prepare, inventory, render, chain, check, round (audio desk), session |
| `editor/` | picture stage + desks + environment (`python -m editor <cmd>`): cut (render a picture cut), kit (fetch fonts, maps, assets), checkmarks, round (video desk), marks, frame, doctor, status, testclip |
| `motion/` | the picture engine (Remotion): shot kinds board, photo, video, map, tv, count, type, chain (`docs/picture.md`) |
| `review-desk/` | the two Review Desks (claude.ai artifacts with a notes database): `audio.html`, `video.html` |
| `projects/<p>/` | one folder per video: `project.json` (channel, sources, Drive, desks, **status**), README (history), data, edits, rounds, session |
| `channels/` | one style bible per YouTube channel; `_default/` until the user starts one |
| `references/` | what the user admires (pacing transcripts, edits, sound), measured, with their words |
| `library/` | curated reusables (methods, code pieces, assets in Drive) with status proven / trial / retired |
| `studio.json` | the Google Drive layout (`Studio/`: inbox, channels/<channel>/<project>, library, references): folder ids |
| `docs/workflow.md` | the stages, commands, checkpoints, what to show the user |
| `docs/user-profile.md` | who you work for: decisions, words, sensitivities, vision |
| `docs/learning-loop.md` | how feedback, references and reusables become knowledge |
| `improve/` | the improvement loop: `backlog.json` (better methods to try, with evidence), `ledger.jsonl` (time per job) — `docs/improve.md` |
| `docs/lessons.md` | mistakes and the rules they produced (1–27 voice and score, 28+ picture and desks) |
| `docs/voice/` | pacing (values learned), treatment (cleaning, inhales, clicks, stretch, chain), upstream advice, session package |
| `docs/sound/` | what six score attempts taught (2026) and the music brief method |
| `docs/inbox.md` | the user's drop point: what they do, how the agent classifies (reference / example / asset / input), files and clears it |
| `docs/picture.md` | the picture engine's shot kinds and the visual direction per video |
| `docs/picture-craft.md` | rules every cut is checked against: attention, pace, transitions, text on a phone, surface, sound with the cut |
| `docs/desks.md` | both Review Desks: publishing, reading notes and marks, replying |
| `docs/environment.md` | setup on any machine, credentials, Drive, asset sources, screenshots, rendering (local / Colab) |

## Skills (`.claude/skills/` = `.agents/skills/`)
| skill | when |
|---|---|
| `session-start` | a fresh session, "continue", "where were we", "set up" |
| `voiceover-intake` | a new take (Gemini TTS → RVC) arrives |
| `voice-review-round` | publish a voice version / process audio desk notes |
| `session-export` | voice signed off: export the voice session (the picture stage's input) |
| `video-review-round` | publish a cut / process video desk notes and marks |
| `learn-from-feedback` | after every round or decision: knowledge, library status, channel bible |
| `add-reference` | the user shares a video, transcript or sound they like |

Review Desks are published with Claude's Artifact tools. An agent without them shares previews through Drive and
collects notes in chat, then records them in `projects/<p>/rounds/` the same way.

## Current state (2026-12-01)
- **One repo now.** The re-pacer (`matmat45/Tarik-re-pacer-and-audio-composer`) was merged in: voice stage, audio desk,
  voice knowledge, Ma-Indar's record. Its score engine was not carried over (six sketches rejected; the user: "maybe it
  was a mistake ... without having anything to look at"): sound is now designed with the picture. The old repo is the
  archive.
- Channel **Tarik Dante** (`channels/tarik-dante/`), the user's first, named 2026-12-01.
- `projects/ma-indar` (Tarik Dante) — voice done (v9 session, no score). Picture v1 rejected (lesson 39); references
  studied, stills r2–r3, then a 15 s moving test (r4: real footage, finish in code, Alexandria) on the video desk,
  round 2, waiting for the user's notes.
- Builds run as 960×540 drafts on a Colab GPU (`editor/plates.py --draft --gpu`, lesson 42); build machines wait 5 min for the next build, then
  stop (guarded on both ends: `docs/environment.md` → Colab). Claude cloud sessions reach the user's Lightning Studio through a Drive bridge; on a persistent machine
  (Antigravity on the user's computer) everything runs locally (`docs/environment.md` → which machine am I on).
- `projects/desk-test` — the video desk test (rounds 0–1): done; the user: "its fine now, the only way to improve is
  when its put to real work".
- Next: the user's notes on the r4 test, then the full first minute with the same pipeline.
