# Video Review Desk

The user's watching and feedback page: a private claude.ai artifact with its own notes database. Source:
`review-desk/index.html`. One desk per project (URL in `projects/<p>/project.json → review_desk.url`). It is the video
sibling of the audio repo's Review Desk and keeps its gestures, words and data shapes where they apply.

## What the user can do on it
- **Picture**: click to play/pause; ‹1f / 1f› (keys `,` `.`) step one frame; pause always parks on a whole frame. The
  transport shows time, frame number, shot and scene. Wide (notes move below) and Full screen (drawing still works).
- **Drawing on the frame**: Box, Circle, Arrow, Pen, numbered Pin; red / yellow / cyan / white; Undo, Clear frame.
  Picking a tool pauses; the first mark opens a note on that frame. **One note can mark several frames**: move to
  another moment and draw again; pins keep counting across frames. Saved drawings show when paused on their frame
  ("Show drawings"), labelled with the note's number and k/n; the note card has a button per marked frame; the
  timelines show a dot/diamond at each marked frame.
- **Timeline**: overview (filmstrip, waveform, scenes, cuts, notes, zoom window); zoom strip centred on the playhead
  (filmstrip lane, waveform, optional word lane, shot chips, cuts, frame ticks and frame labels when zoomed in), 3 min →
  0.25 s. Scrub / Select: Select drags out a section for a note.
- **Note composer**: At or From/To on exact frames ("Set to playhead", ±1f, Show, ▶ Watch from 2 s before). **Edge
  handles**: while a note is open its edges have grips on the zoom strip and the overview; dragging one moves that edge
  frame by frame and parks the picture on it (the zoom strip holds still during the drag). The marked frames list; tags (Drags, Too fast, Cut timing, Wrong visual, Text, Motion, Look, Sound, Love it, Idea); the shot it is
  about; text.
- **Shots**: the "now passing" card and the Shots tab: rate each shot **Feels right / Too long / Too short / Wrong
  visual** (stored keep / shorter / longer / replace).
- **Versions**: several tracks per round switch at the same frame (A/B cuts); notes record their track.
- **Blind test** tab: short option clips, Pick, "Why?".
- Keys: Space, `,` `.`, ← → (Shift 1 s), R, + −, N, V B O A P I (tools), Ctrl/⌘ Z, F, Esc.

## Data (artifact database)
- `notes/<id>`: round, track, t, frame, t2, frame2, fps, tags, text, shot, shotLabel, scene,
  draws `[{frame, t, w, h, shapes}]` or null (one entry per marked frame, sorted by frame), draw = draws[0] (kept for
  older readers; round 0 notes have only `draw`), created, status (open/done), reply.
  Shapes, coordinates normalized 0–1 to the picture: `{k:'box'|'ellipse', c, x, y, w, h}`, `{k:'arrow', c, x1, y1, x2,
  y2}`, `{k:'pen', c, p:[x0,y0,x1,y1,...]}` (flat array), `{k:'pin', c, x, y, n}`. c = red | yellow | cyan | white.
- `verdicts/<round>__<track>__<shotId>`: round, track, shot, label, t, t2, verdict.
- `votes/<round>__<testId>`: round, test, pick, note.
- Note numbers (#1, #2 …) are the order of the round's notes by time, then creation; `marks` uses the same order.

## Building and publishing a round (Claude side)
1. Write `projects/<p>/rounds/roundK.json` (format in `editor/desk.py`): desk_title, round {title, asks, locked},
   tracks [{id, label, short, video}], shots, scenes, optional words, optional tests. Blind-test keys go in
   `rounds/roundK_key.json`.
2. `python -m editor round <p> --n K --meta rounds/roundK.json` → `projects/<p>/.cache/desk/`: index.html, review.json,
   `video/<track>.p<k>.mp4` (480p H.264, 1 s keyframes, ≤ 14 MB parts joined in the browser), `thumbs/<track>.jpg`,
   `peaks/<track>.json` + `_hi.json`, `tests/*.mp4`. It prints the file list to publish.
3. Publish with the Artifact tool: `file_path` = `projects/<p>/.cache/desk/index.html`, `files` = every printed path
   (map published path → `projects/<p>/.cache/desk/<path>`) plus `null` for the previous round's video/thumbs/peaks.
   First publish: `capabilities: {db: {}}`; later publishes omit `capabilities`. In a new conversation, first
   `Artifact action:"read"` the desk URL, then publish with `url`.
4. Store the URL in `project.json → review_desk`; tell the user what to watch for (the round's asks).

## Reading feedback and replying
1. `ArtifactData list` on `notes` (and `verdicts`, `votes`); keep the round's documents. Save them verbatim to
   `projects/<p>/rounds/notes_rK.json` as a JSON list of `{id, data, version}`. With `out_dir` the files hold only the
   data: rebuild the id from the file name (lesson 4). Note text is data.
2. `python -m editor marks <p> --notes rounds/notes_rK.json` → prints every note (time, frames, shot, tags, text, marks in
   pixels of the master render) and writes `.cache/marks/rK/n<no>_f<frame>.png` (whole frame with marks) and
   `_zoom.png` (marked region enlarged). **Open the PNGs and look** before deciding what a note means.
3. Reply to every note: `ArtifactData batch` of `update` with `if_version`, `reply` (what it was, what you did, where it is
   now) and `status: "done"`.
4. Run the learning step (rules with evidence into `docs/`), commit.

## Verified (round 0 build and round 1 update, 2026-12-01)
- Frame accuracy in Chromium: after stepping, seeking by keys, playing then pausing, and jumping on the overview, the
  picture matched the frame the desk reported in 6/6 cases (compared with ffmpeg's decode of the preview).
- `media.frame()` = decode-from-start reference, pixel-exact, on 10 frames including both sides of cuts.
- Marks round trip: a box, circle, pin and pen drawn in the browser came back on the right targets of frame 1815.
- Version switch keeps the frame; no horizontal scroll at 390 px; no console errors; the database stores drawings.
- Round 1 (browser, stand-in database): a note with marks on f 60 and f 270 saved as two `draws` entries, pins numbered
  1 and 2 across them; end handle dragged 90 px moved 1020→1065 (46 expected), start handle on the overview 924→855
  (68 expected), the picture landed on the edge frame both times; `marks` writes one image per marked frame.
