---
name: voiceover-intake
description: Start a new voiceover project in this repo - when the user hands over a new take (Gemini TTS -> RVC) from Google Drive, or says "new voiceover", "new episode", "start pacing this one". Sets up the project folder, fetches the take, analyses, aligns, cleans and proposes the first paceout, then opens round 1 on a Review Desk.
---

# Voiceover intake

Read `AGENTS.md`, `docs/user-profile.md`, the channel bible, `docs/workflow.md` and `docs/voice/pacing.md` first. Work step by step: the user
listens before each next step.

## 1. Get the files
1. Drive sign-in if needed (`docs/environment.md`; give the user the URL, they paste the code).
2. Ask where the files are if not said. Expect: the take (WAV after RVC), the directed script (.md), the Gemini
   transcription export (.json). Resolve the folder with `pacer.drive.resolve(path)` and `pacer.drive.ls(id)`; show the user
   what is there before downloading.
3. Create `projects/<slug>/` from `projects/ma-indar/project.json` as a template: title, channel (ask only if it is not
   obvious; `null` = default), script path, `transcript` (the path `script/<slug>_transcript_export.json`, not prose:
   `pacer transcript` opens it), `sources` (Drive ids), `drive.input_folder`, `drive.output_folder` (the agent's
   choice, never the user's chore: `Studio/channels/<Channel>/<project>/versions/`, `docs/environment.md` → Drive
   layout), empty `desks`, `status`.
4. Put the script in `projects/<slug>/script/`. Download the export to `projects/<slug>/script/<slug>_transcript_export.json`
   (git-ignored), then:
   ```
   python -m pacer fetch <slug>
   python -m pacer transcript <slug>
   ```
5. Tell the user: duration, format, sample rate, file layout.

## 2. Analyse (report numbers, no changes yet)
```
python -m pacer analyze <slug>
python -m pacer align <slug>        # ~3 min / 10 min of audio
python -m pacer prepare <slug>
python -m pacer inventory <slug>
```
Report: pause stats (median, longest), scene-break pauses vs sentence pauses, block boundaries with no pause, blocks where
the directed slowdown did not happen (words/s vs baseline), clicks found, seconds cleaned. Note anything new about this
take compared with `docs/voice/treatment.md` (it may be a different TTS voice or RVC model).

## 3. First paceout (v1)
- Write `projects/<slug>/edits/edits_v1.json` from the inventory using `docs/voice/pacing.md` and the channel bible (contrast; scene breaks 2.5-4 s;
  setup/beat/punch; grief; momentum; use the calibration table). Every entry: `gap` or `at`, `target`, `where`, `why`
  tied to the listener map. Stretches only if the user wants them for this voice (PSOLA, <= 8 %).
- Where words run together and a beat is needed, prefer asking the user to regenerate that line with a comma
  (`docs/voice/upstream.md`).
- Render, chain, check:
  ```
  python -m pacer render <slug> --edits edits/edits_v1.json --ver v1
  python -m pacer chain <slug> --ver v1
  python -m pacer check <slug> --ver v1
  ```
  Report the check numbers. A guard failure means an edit would cut a word: fix the edit, never bypass.

## 4. Round 1
Create the project's audio Review Desk (`docs/desks.md` → New project desk; URL in `desks.audio`) and publish round 1 with the
`voice-review-round` skill. Archive `voice_v1.wav` to the Drive output folder; record ids in `project.json`. Commit.
