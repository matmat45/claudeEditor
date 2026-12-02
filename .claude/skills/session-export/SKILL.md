---
name: session-export
description: Export the signed-off voice as a session package, the picture stage's input in this repo - when the voice is signed off, or the user asks for "the session", "the package", "final files for the editor". Exports the non-destructive session package (decisions, words and markers on the output timeline, cleaning and chain records, re-render commands) and uploads the previews to Drive.
---

# Session export

Spec: `docs/voice/session-package.md`. The voice session is the picture stage's input: a project the picture stage can change
and re-render (every word and pause on the output timeline), plus previews in Drive. After export, set the project's
status to the picture stage (`docs/workflow.md` → checkpoints).

1. Make sure the version is rendered, chained and checked (`pacer check` numbers in hand).
2. `python -m pacer session <p> --ver vN` → `projects/<p>/session/` (session.json, README.md, voice/, timeline/).
   Sanity-check: word count = aligned words minus removed blocks; `music_room` = scene breaks; sentences ~ script sentences.
3. Previews to Drive (project output folder, subfolder `session_vN/`): `renders/voice_vN.wav`. Music stems and the
   reference mix come later, from the picture stage's score (`score/`). Record the Drive ids in `project.json → previews` and re-run the export so
   `session.json` carries them.
4. Commit `projects/<p>/session/` and push. Give the user: what the package contains, where the previews are, how to
   re-render it (the README inside the package), and what comes next (the picture stage, `docs/workflow.md` → 2;
   music and effects are designed with the picture).
