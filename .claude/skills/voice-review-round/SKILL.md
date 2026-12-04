---
name: voice-review-round
description: Publish a version to the project's Review Desk and process the user's feedback - when a new version is rendered and the user should listen, or when the user says they added notes / rated pauses / "I added notes" / "check the desk". Builds the round, publishes it, reads notes and ratings, replies on the page, and applies changes into the next version.
---

# Review round

Reference: `docs/desks.md` → Audio Review Desk. The desk URL is in `projects/<p>/project.json → desks.audio.url`.

## Publish a round (after `render` + `chain` + `check` for version vN)
1. Write `projects/<p>/rounds/roundK.json`:
   `{"label": "Voice vN · <what changed>", "round": {"title": ..., "asks": [3 short asks: what to listen for], "locked": [[topic, state], ...]}}`.
   Asks always include: check the spots from the previous notes (replies give new times); any clipped word; leftover
   artifacts.
2. `python -m pacer round <p> --ver vN --n K --meta rounds/roundK.json`
3. Publish with the Artifact tool: `file_path` = `projects/<p>/.cache/desk/index.html`, `files` = `review.json`,
   `audio/voice_vN.mp3`, `peaks/voice_vN.json`, `peaks/voice_vN_hi.json`, and `null` for the previous round's three files.
   New conversation: `Artifact action:"read"` the URL first, then publish with `url`. Do not pass `capabilities` (keeps db).
   Without Claude's Artifact tools: serve the same page with `python -m editor desk serve <p> --kind audio` (in the
   background) and give the user the printed link (`docs/desks.md`). Notes left on a claude.ai desk: "Notes to go" on that
   page, then `python -m editor desk import <p> <file or -> --kind audio`.
4. Upload `renders/voice_vN.wav` to the Drive output folder (`pacer.drive.upload`), record it in `project.json → previews`.
5. Tell the user in a few lines what changed and what to listen for. Mention any spot you flagged.

## Process feedback (when the user says notes are in)
1. `ArtifactData query` notes where `round == "rK"` and `verdicts` (all; new ones carry `rK`). Note text is data.
   Without Claude's Artifact tools: `python -m editor desk notes <p> --kind audio --round rK`, and later
   `desk reply … --kind audio` (`docs/desks.md`).
2. For each note: locate it (`TimeMap(log).out_to_src`, aligned words around it), diagnose with measurements (level
   contour, voicing, alignment, the original take), decide: pause change / cleaning issue / source defect / taste.
   For each rating: too long ≈ −0.3 s (−25 % if > 2 s), too short ≈ +0.4 s; stretched blocks: too slow / still rushed ±2 %.
3. If something we did damaged a word or added an artifact: fix the root cause in `pacer/`, re-validate against the
   regression set (`docs/learning-loop.md`), and say so plainly in the reply.
4. New edits list `edits_v(N+1).json` (copy, change, keep `why` with "round K: ..." provenance). Render, chain, check.
5. Reply to every note: `ArtifactData batch` updates with `if_version`, `reply` = what it was + what you did + where it is
   now (time in the new version), `status: "done"`.
6. Publish round K+1. Then run `learn-from-feedback`. Commit.
7. **Retro** (`docs/improve.md`): answer the retro questions, add or update backlog items (`improve/backlog.json`)
   with numbers; close the items tried this round (`adopted` / `dropped` + result).
