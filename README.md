# claudeEditor

The editing brain for faceless documentaries: builds the picture (visuals, b-roll, motion graphics, text, SFX) on the
audio session made by the re-pacer repo, learns the user's taste from references and review rounds, and keeps reusable
pieces. Start with `CLAUDE.md`.

- `editor/` — toolkit (`python -m editor --help`): Review Desk rounds, the user's marks on exact frames, frame extraction
- `review-desk/` — the Video Review Desk (claude.ai artifact): frame-accurate playback, notes, sections, drawing on the
  frame, shot ratings, versions, blind tests
- `projects/<name>/` — one folder per video (decisions, data, feedback); media stays in Google Drive
- `docs/` — the brain: review desk, user profile, lessons
