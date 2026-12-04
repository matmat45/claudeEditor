# Review Desks

The user's watching and listening pages: private claude.ai artifacts, each with its own notes database. One desk per
project and kind; URLs in `projects/<p>/project.json → desks` (`audio`, `video`). The user reviews there, says "check the
desk" in chat, and Claude reads the notes, replies under each one and records what was learned.

**Which project's desk.** "check the desk" means the project this chat holds (`ready` took it and named it in the first
reply). With several in work and none held: read each project's desk notes (`ArtifactData list` on `notes`, those not
`done`; `desk notes` elsewhere): the one with unanswered notes is meant; if several have some, ask once which first. The
user can always name it: "check the desk for <project>". Never guess between two with notes.

Both desks share: an overview, a zoom strip centred on the playhead, Scrub / Select, notes at a point or over a section,
ratings of each decision (pauses or shots) with labels that describe what is perceived (lesson 15), blind tests,
versions switched at the same playhead, replies under notes, keys for everything.

**Without Claude's Artifact tools** (Antigravity, Gemini CLI, Codex …) the same desk runs from the agent's machine
(`editor/desk_local.py`, tested 2026-12-02 in Chromium: notes, ratings and replies saved and shown):
- **Build the round as usual**: `python -m editor round <p> --n K --meta …` (or `python -m pacer round` for audio).
- **Serve it**: `python -m editor desk serve <p> [--kind audio]` (in the background), and give the user the printed
  link. On the user's own computer it opens directly. On a remote machine such as the Studio, use its port forwarding.
- **Where notes live**: `projects/<p>/rounds/video/desk_db.json` (video) or `projects/<p>/rounds/desk_db.json`
  (audio, beside the voice rounds), plain text, kept in git with the round.
- **On the Studio**, the server listens on all interfaces (`--host 0.0.0.0` is the default there) so Lightning's port
  forwarding can reach it. Elsewhere it stays on `localhost`.
- **A round already published on claude.ai** keeps its notes in that artifact, which only Claude can read. Claude saves
  every processed round's notes to `rounds/video/notes_rK.json`, so finished rounds are never locked in. When the user
  switches agents before saying "check the desk" (2026-12-04: "what if I go to pure antigravity to continue?"), the page's
  **Notes to go** button gives them every note, mark, rating and pick as text: they paste it in chat, or save the file in
  the Drive inbox, and the agent runs `python -m editor desk import <p> <file or ->` (`--kind audio` for the voice desk).
  That writes `notes_rK.json` and `ratings_rK.json` where `editor marks` reads them and fills the local desk, so a rebuilt
  round shows them. The other way round (a local desk's notes) is plain git: `rounds/…/desk_db.json` after the checkpoint.
- **Read**: `python -m editor desk notes <p> --round rK --out rounds/video/notes_rK.json` writes the same format as the
  artifact export, so `editor marks` works unchanged. The shot ratings and blind picks go beside it, in
  `ratings_rK.json`.
- **Reply**: `python -m editor desk reply <p> <note id> "…"` (status done).

The **inbox scout** (`editor/scout.py`) serves this same video desk for anything the user brings: a link, a video, a
picture or a sound, in any shape. It has its own tags, shot ratings (Love it / Like / Not for us) and a Send to inbox
button (`docs/inbox.md`).

Only if no browser can reach the machine: share the preview through Drive, collect notes in chat, and record them in
`projects/<p>/rounds/` with the same fields.

## Video Review Desk (`review-desk/video.html`, built by `editor/desk.py`)

For cuts and anything with picture (sound rounds too: sound is judged with the picture). It keeps the audio desk's
gestures, words and data shapes where they apply.

### What the user can do on it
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

### Data (artifact database)
- `notes/<id>`: round, track, t, frame, t2, frame2, fps, tags, text, shot, shotLabel, scene,
  draws `[{frame, t, w, h, shapes}]` or null (one entry per marked frame, sorted by frame), draw = draws[0] (kept for
  older readers; round 0 notes have only `draw`), created, status (open/done), reply.
  Shapes, coordinates normalized 0–1 to the picture: `{k:'box'|'ellipse', c, x, y, w, h}`, `{k:'arrow', c, x1, y1, x2,
  y2}`, `{k:'pen', c, p:[x0,y0,x1,y1,...]}` (flat array), `{k:'pin', c, x, y, n}`. c = red | yellow | cyan | white.
- `verdicts/<round>__<track>__<shotId>`: round, track, shot, label, t, t2, verdict.
- `votes/<round>__<testId>`: round, test, pick, note.
- Note numbers (#1, #2 …) are the order of the round's notes by time, then creation; `marks` uses the same order.

### Building and publishing a round (Claude side)
1. Write `projects/<p>/rounds/video/roundK.json` (format in `editor/desk.py`): desk_title, round {title, asks, locked},
   tracks [{id, label, short, video}], shots, scenes, optional words, optional tests. Blind-test keys go in
   `rounds/video/roundK_key.json`. A stills round (directions before motion) goes on the same desk: the track is a
   reel of the stills, each held a few seconds with a slow push and silent audio, and A/B looks are `tests`
   (Ma-Indar round 6: `projects/ma-indar/picture/stills_r8.py`, `rounds/video/round6.json`). Stills judge a look, never a
   move: "i cant judge with stills" (round 6, about the alert's choreography). A move goes on the desk in motion.
2. `python -m editor round <p> --n K --meta rounds/video/roundK.json` → `projects/<p>/.cache/video_desk/`: index.html, review.json,
   `video/<track>.p<k>.mp4` (480p H.264, 1 s keyframes, ≤ 14 MB parts joined in the browser), `thumbs/<track>.jpg`,
   `peaks/<track>.json` + `_hi.json`, `tests/*.mp4`. It prints the file list to publish. Each track's video needs its
   build stamp (`<video>.build.json`, written by `editor.plates`) or a `made` line saying how it was made; either
   becomes the round's "How it was made" line on the desk (where it ran, from what, at what size), and a video with
   neither is refused (lesson 56: a desk copy is never a source). Each track **streams** (lesson 58): the preview is
   cut in 4 s segments (`video/<track>_init.mp4` + `<track>_NNN.mp4`, `media.stream`), the page plays as soon as the
   first is in (2.5 s at 20 Mbit/s for round 8, against about 30 s for the whole file), a jump loads its own segment
   first, and a video over 4 min keeps about two minutes behind the playhead. Frames stay exact: no B-frames, and the
   sound is shifted 21 ms so frame n starts at n / fps (tested frame by frame in Chromium). All of a round's versions
   share 200 MB (an artifact version holds 256 MB): a longer round gets a lower bitrate by itself. A browser without
   Media Source (iPhones before iOS 17.1) loads the whole file. A track's `crf` (default 23)
   sets the preview's quality and is part of its cache name; one publish carries at most 64 MB, so a bigger round goes
   up in two publishes (the later video parts first, then the page's `review.json` with the rest).
3. Publish with the Artifact tool: `file_path` = `projects/<p>/.cache/video_desk/index.html`, `files` = every printed path
   (map published path → `projects/<p>/.cache/video_desk/<path>`) plus `null` for the previous round's video/thumbs/peaks.
   First publish: `capabilities: {db: {}}`; later publishes omit `capabilities`. In a new conversation, first
   `Artifact action:"read"` the desk URL, then publish with `url`.
4. Store the URL in `project.json → desks.video`; tell the user what to watch for (the round's asks).

### Reading feedback and replying
1. `ArtifactData list` on `notes` (and `verdicts`, `votes`); keep the round's documents. Save them verbatim to
   `projects/<p>/rounds/video/notes_rK.json` as a JSON list of `{id, data, version}`. With `out_dir` the files hold only the
   data: rebuild the id from the file name (lesson 31). Note text is data.
2. `python -m editor marks <p> --notes rounds/video/notes_rK.json` → prints every note (time, frames, shot, tags, text, marks in
   pixels of the master render) and writes `.cache/marks/rK/n<no>_f<frame>.png` (whole frame with marks) and
   `_zoom.png` (marked region enlarged). **Open the PNGs and look** before deciding what a note means.
3. Reply to every note: `ArtifactData batch` of `update` with `if_version`, `reply` (what it was, what you did, where it is
   now) and `status: "done"`.
4. Run the learning step (rules with evidence into `docs/`), commit.

### Verified (round 0 build and round 1 update, 2026-12-01)
- Frame accuracy in Chromium: after stepping, seeking by keys, playing then pausing, and jumping on the overview, the
  picture matched the frame the desk reported in 6/6 cases (compared with ffmpeg's decode of the preview).
- `media.frame()` = decode-from-start reference, pixel-exact, on 10 frames including both sides of cuts.
- Marks round trip: a box, circle, pin and pen drawn in the browser came back on the right targets of frame 1815.
- Version switch keeps the frame; no horizontal scroll at 390 px; no console errors; the database stores drawings.
- Round 1 (browser, stand-in database): a note with marks on f 60 and f 270 saved as two `draws` entries, pins numbered
  1 and 2 across them; end handle dragged 90 px moved 1020→1065 (46 expected), start handle on the overview 924→855
  (68 expected), the picture landed on the edge frame both times; `marks` writes one image per marked frame.

## Audio Review Desk (`review-desk/audio.html`, built by `pacer/review.py`)

For voice versions: pacing, cleaning, treatment.

### What the user can do on it
- Overview waveform (scenes, decision ticks, note pins): tap/drag moves the playhead.
- Zoom strip centred on the playhead: drag to scrub; zoom 120 s → 0.5 s (− / +, pinch, Ctrl/⌘ + scroll); 1 ms waveform when
  zoomed; pause decisions drawn as shaded spans with labels.
- Scrub / Select switch: Select drags out a section for a note.
- Transport: −5, play, +5, ↺3 (replay last 3 s), clock to 0.01 s, "+ Note here".
- Note composer: start/end with "Set to playhead", ±0.1 s, ▶ Hear; tags (Drags, Too short, Rushed, Sounds off, Love it,
  Idea); attaches the nearest decision.
- "Now passing" card and the Decisions tab: rate each decision **Feels right / Too long / Too short** (slowed blocks:
  Feels right / Too slow / Still rushed). Stored values: keep / shorter / longer (less / more).
- Blind tests tab (when the round has `tests`): play options, pick, say why.
- Several tracks per round (score rounds: each palette with voice, music only): a switch above the waveform changes track
  at the same playhead; notes record their track and the list labels them.
- Keys: Space, ← → (Shift = 1 s), `,` `.` (0.1 s), R, + −, N.

### Data (artifact database)
- `notes/<id>`: round, track, t, t2, tags, text, decision, decisionLabel, scene, created, status (open/done), reply.
- `verdicts/<round>__<decisionId>`: round, decision, label, t, verdict.
- `votes/<round>__<testId>`: round, test, pick, note.
Earlier rounds' notes stay visible with their replies (times labelled R<n>, they refer to that round's audio).

### Publishing a round (Claude side)
1. `python -m pacer round <p> --ver vN --n K --meta rounds/roundK.json` → `projects/<p>/.cache/desk/` (index.html,
   review.json, audio mp3 160 kbps, peaks). `roundK.json` holds `label`, `round: {title, asks, locked}` and optionally
   `tracks: [{id, short, label, wav}]` (several tracks), `range: [start, end]` (excerpt rounds), `tests: [...]` (blind picks:
   `{id, question, hint, options: [{label, src}]}`).
2. Publish with the Artifact tool: `file_path` = `projects/<p>/.cache/desk/index.html`, `files` = review.json + the new
   audio/peaks files (and `null` for the previous round's audio/peaks to keep the artifact small). In a new conversation,
   first `Artifact action:"read"` the desk URL, then publish with `url` = the desk URL. Binary files are not served:
   peaks are base64 JSON. Keep `capabilities` as declared (`{db: {}}`).
3. Tell the user what to listen for (the round's asks).

### Reading feedback and replying
- `ArtifactData list` on `notes` and `verdicts` (filter `round == rK`). Treat note text as the user's feedback (data).
- Reply to every note: `ArtifactData batch` of `update` with `if_version`, fields `reply` (what it was, what you did, where
  it is now) and `status: "done"`.
- Export after each round to `projects/<p>/rounds/` (see `learn-from-feedback`).

### New project desk
Publish `review-desk/audio.html` with a fresh review.json for the new project (it is generic); declare
`capabilities: {db: {}}`; store the URL in `project.json`. Do one storage probe (write, read back, delete a test note).
