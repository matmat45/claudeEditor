# Lessons: mistakes and the rules they produced

Each entry: what happened, how it was found, the rule now in force. Newest at the bottom. Never delete an entry; add a
new one that supersedes it. The audio repo's `docs/lessons.md` applies too (notably 3: measurements screen, blind tests
decide; 15: labels describe what is seen or heard; 16: sanity-check your own measuring code).

1. **A capped flex column squeezes its children** (desk build, browser test before publishing: with a long shot list the
   side panel's tab bar shrank to 20 px and the tabs could not be clicked). → Children of capped flex columns get
   `flex-shrink:0`; the tab bar is sticky inside the panel.
2. **Overlays on the picture hide what the user judges** (desk build: the paused-time label covered the corner of the
   frame). → Nothing is drawn on the picture except the user's own marks; time and frame live in the transport bar.
3. **Local previews lie about text encoding** (desk build: `python -m http.server` serves no charset, so "·" showed as
   "Â·"). The published artifact adds the charset. → For local browser checks, prepend `<meta charset="utf-8">` to the
   served copy only.
4. **An export that drops ids** (round 0 feedback: `ArtifactData list` with `out_dir` writes each note's data to
   `<id>.json` without the id inside; the first `notes_r0.json` I saved had no ids, so replies could not have been
   addressed). Caught before replying. → Save exports as `[{id, data, version}]`, rebuilding the id from the file name
   (`docs/review-desk.md`, skill step 1).
5. **A one-shot selection and a one-frame drawing model** (round 0, user: "it have to be a perfect selection on the first
   try"; "what if one note needs to have multiple frames annotated?"). → Everything set on the timeline stays adjustable
   (edge handles); a note holds marks on any number of frames (`draws`).
