---
name: video-review-round
description: Publish a video version to the project's Video Review Desk and process the user's feedback - when a new cut or preview is rendered and the user should watch, or when the user says they added notes / marks / ratings / "check the desk". Builds the round, publishes it, reads notes, renders the user's drawn marks on the exact frames to look at them, replies on the page, and applies changes into the next version.
---

# Video review round

Reference: `docs/desks.md` → Video Review Desk (and which project's desk). The URL: `projects/<p>/project.json → desks.video.url`.

**Before anything**, even before reading notes: `python -m editor ready <p>`; any sign-in links it prints go to the
user in your first reply, all at once (lesson 57). Read and plan while they sign in.

Before building: `python -m editor improve --for <build|type|score|qa>` (one or two items on the path). A video's first
picture round is its direction (`docs/direction.md` → each video's direction), unless the client chose a look.

## Publish a round
0. Frames drawn in code render first through `python -m editor.engine` (budget, farm, changed chunks: `docs/speed.md`).
   Build from the sources through the real pipeline (`python -m editor.plates <spec> --draft --gpu`: it asks Colab for
   T4 and L4 from its first second and races this machine's CPU; watch its 30 s progress lines and act on a stall
   within minutes). `editor round` refuses a video without its build stamp, and shows the user how each was made; a
   video made another way needs the track's `made` line saying how. Never a desk copy or another compressed render
   (lesson 56). Say in the round's asks anything else that limits what the user sees or hears.
1. Write `projects/<p>/rounds/video/roundK.json` (desk_title, round {title, asks (3 short asks: what to watch for, always
   including "check the spots from the previous notes"), locked}, tracks, shots, scenes, words, tests). Blind-test key
   → `rounds/video/roundK_key.json`.
2. `python -m editor round <p> --n K --meta rounds/video/roundK.json` (prints the files to publish).
3. Artifact publish: `file_path` = `projects/<p>/.cache/video_desk/index.html`, `files` = the printed paths mapped to
   `projects/<p>/.cache/video_desk/<path>`, plus `null` for the previous round's video/thumbs/peaks files. Over 64 MB:
   two publishes (the later segments with the old page first, then the page, `review.json` and the rest). New
   conversation: `Artifact action:"read"` the URL first, then publish with `url`. Do not pass `capabilities` again.
4. The full-quality render goes to Drive (`versions/picture_r<N>/`) by itself: `editor round` starts the upload detached and
   `rounds/video/kept.json` records it; `checkpoint` says when a round's is missing (lesson 74: none was kept for rounds 9-17).
5. Tell the user in a few lines what changed, what to watch for, and the round's proposal (one idea they did not ask for).

Without Claude's Artifact tools (Antigravity, other agents): after step 2, serve the desk with
`python -m editor desk serve <p>` (background) and give the user the link. Read the notes with
`python -m editor desk notes <p> --round rK --out rounds/video/notes_rK.json`, and reply with
`python -m editor desk reply <p> <id> "…"` (`docs/desks.md`). The steps below are the same. Notes the user left on a
claude.ai desk (Claude published that round) are not readable here: ask them to press **Notes to go** on that page and
paste the text (or drop the saved file in the Drive inbox), then `python -m editor desk import <p> <file or ->`.

## Process feedback
1. `ArtifactData list` notes, verdicts, votes (other agents: `desk notes`). Save the notes verbatim to `projects/<p>/rounds/video/notes_rK.json` as
   `[{id, data, version}]` (with `out_dir`, rebuild the id from each file name). Ratings and votes → `rounds/video/ratings_rK.json`.
2. `python -m editor marks <p> --notes rounds/video/notes_rK.json`; open every `_zoom.png` and full-frame PNG it lists. Say
   what you see under each mark before deciding what the note asks for.
3. For each note, hear the feeling and name its class (`docs/direction.md` → dictionary), then sweep the whole cut for
   that class and fix every instance this round, saying which ("solve this kind of problems in any other shots").
   Then decide: timing (cut, hold, pace), picture (replace, reframe, grade), text, motion, sound. Too long ≈ cut 15–25 %
   of the shot; too short ≈ +0.5–1 s; wrong visual → propose a replacement.
4. Treat, do not default: for each move or transition write three treatments in the brief (the default, a good one, the
   best for this story: `craft.*` cards, `editor/moves.py`; sketch a new move first). Build it from data (`why: "round
   K: ..."`), render, then **watch it back** once: `python -m editor qc` (tells), its contact sheet, a strip of each
   transition, the first 20 s; fix the three weakest moments and each tell you cannot justify (no fault-hunting: lesson 59).
5. Reply to every note (`ArtifactData batch`, `update` with `if_version`: `reply` = what it was + what you did + where it is
   now, `status: "done"`).
6. Publish round K+1. Record what was learned (`docs/user-profile.md`, `docs/lessons.md`, style rules with evidence).
   Commit.
7. **Retro** (`docs/improve.md`): `python -m editor improve ledger`, answer the retro questions, add or update backlog
   items (`improve/backlog.json`) with numbers; close the items tried this round (`adopted` / `dropped` + result).
