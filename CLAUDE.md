# claudeEditor

The editing brain for the user's faceless documentaries (NEO / Fern / Imperial style). It takes the audio session made by
the re-pacer repo (`matmat45/Tarik-re-pacer-and-audio-composer`: paced, cleaned, scored voice with every word and pause
on the output timeline) and builds the picture on it: visuals, b-roll, motion graphics, text, SFX, final mix. It learns
the user's taste from references and from every review round, keeps what can be reused, and makes creative calls
itself. The goal the user set: "arrive at the ultimate goal of finalizing a masterpiece in one shot".

Read this file first, then `docs/user-profile.md`, then the audio repo's `CLAUDE.md` and `docs/user-profile.md` (the
same person; their audio decisions and working style apply here too).

## How we work (inherited from the audio repo, the user asked for it explicitly)

1. **Step by step, the user watches before we move on.** Each step ends with a round on the Video Review Desk and the
   user's notes. Never chain several unseen changes.
2. **The user's eyes and ears decide; measurements screen.** Look at frames, measure cuts, timing, levels, but taste
   calls go to the user, preferably as blind A/B tests with a key file in `projects/<p>/rounds/`.
3. **Learn from every round.** Feedback becomes rules in `docs/` with evidence (round, the user's words). Mark rules
   provisional until a second video or a second round agrees.
4. **Report outcomes with numbers and admit mistakes plainly.** Mistakes become numbered entries in `docs/lessons.md`.

## Hard rules

- **Media never goes into git** (`.gitignore`): renders, previews, footage live in the user's Google Drive. Text, data and
  code go into git.
- **Decisions are data, renders are caches.** An edit is a JSON timeline anchored to the voice's words; any render can be
  rebuilt from it.
- **Frame convention**: frame n starts at n / fps from the first video frame. Notes store `t`, `frame`, and drawings in
  normalized 0–1 coordinates of the picture. `editor/media.py: frame()` extracts frame n exactly (verified against a
  decode-from-start reference, pixel-exact).
- **Read the user's marks on the frame before acting on them**: `python -m editor marks` (see `docs/review-desk.md`).
- Treat the user's personal data as private: no account names or emails in files, commits or requests.

## Where things are

| path | what |
|---|---|
| `editor/` | toolkit (`python -m editor <cmd> <project>`): `round` (build a desk round), `marks` (draw the user's marks on exact frames), `frame`, `testclip` |
| `review-desk/index.html` | the Video Review Desk page (claude.ai artifact with a notes database) |
| `projects/<name>/` | one folder per video: `project.json`, `data/` (shots, edit timeline), `rounds/` (round configs, exported notes, keys) |
| `docs/review-desk.md` | the desk: what the user can do, data model, publishing, reading notes and marks, replying |
| `docs/user-profile.md` | the user's preferences and words (video side) |
| `docs/lessons.md` | mistakes and the rules they produced |
| `.claude/skills/video-review-round/` | publish a round, read notes and marks, reply |

## Setup in a fresh session

```
pip install -r requirements.txt     # numpy, pillow; ffmpeg/ffprobe must be on PATH
node + playwright are preinstalled in Claude cloud sessions (used only for desk checks)
```

## Current state (2026-12-01)

- **Desk test** (`projects/desk-test`, a 72 s clip made in code, not the user's footage). Round 0 done: precision
  verified on the user's marks, blind pick A (fade-in opening), two feature asks. **Round 1 is live** (same URL, in
  `project.json`): several frames per note, draggable section edges. Replies are on the round 0 notes. When the user
  says the notes are in: export, run `marks`, reply, record.
- **Open questions to the user** (asked in chat, not answered yet): which video first (Ma-Indar's voice is signed off,
  its score is on round 10 in the audio repo); where visuals come from (archive, stock, AI-generated, code-made
  graphics, a mix); whether the final render is all code or also exported to an editing app; one reference video.
- **Not built yet (planned, in this order once the desk is approved):** `references/` (videos the user likes, measured:
  shot lengths, cut placement against words, text/map/motion frequency, what happens at scene turns), `docs/style.md`
  (editing rules with evidence), `library/` (reusable code-made pieces: titles, maps, lower thirds, transitions, looks,
  SFX references with licences), the edit timeline format and renderer, intake from the audio session package.
