---
name: voiceover-intake
description: Start a new voiceover project in this repo - when the user hands over a new take (Gemini TTS, then RVC) through the Drive inbox or a link, or says "new project", "new voiceover", "new episode", "start pacing this one". Sets up the project folder, fetches the take, analyses, aligns, cleans and proposes the first paceout, then opens round 1 on a Review Desk.
---

# Voiceover intake

Read `AGENTS.md`, `docs/user-profile.md`, the channel bible, `docs/workflow.md` and `docs/voice/pacing.md` first. Work step by step: the user
listens before each next step.

## 1. Get the files
1. Drive sign-in if needed (`docs/environment.md`; give the user the URL, they paste the code).
2. The files arrive in the Drive inbox or as Drive links (GUIDE §5): the take (WAV after RVC), the direction script
   given to Gemini (.md or .txt), Gemini's word-timed transcript (.json). List the inbox, say which file is which, and
   ask in one line only for a missing one.
3. Make the video's folders and file the hand-over (slug: short, Latin; channel: the one named, else the current one):
   `python -m editor.studio_layout project <slug> --channel <channel> <inbox name or Drive link> ...`. Inbox items
   are moved into `input/` (no copy, same ids); a file elsewhere is linked and stays put. Folder ids go to
   `projects/<slug>/project.json → drive`; safe to re-run.
4. Complete `project.json` (`projects/ma-indar/project.json` shows every field): title, channel, script path,
   `transcript` (the path `script/<slug>_transcript_export.json`, not prose: `pacer transcript` opens it), `sources`
   (each file's own Drive id as the command printed it, never a shortcut's), empty `desks`, `status`.
5. Put the script in `projects/<slug>/script/` and the export in `script/<slug>_transcript_export.json` (git-ignored),
   then `python -m pacer fetch <slug>` and `python -m pacer transcript <slug>`.
6. Tell the user: duration, format, sample rate, and where their files are now (moved into `input/`, or linked).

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
