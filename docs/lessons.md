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
