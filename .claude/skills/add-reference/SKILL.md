---
name: add-reference
description: File something the user admires as a reference - when the user shares a video, a channel, a transcript, a scene, a shot, a sound or a link and says they like its pacing, editing, visuals, music or sound design ("look at this", "I like how they...", "reference", "inspiration"). Records their words, measures what can be measured, extracts recipes into the library and proposes provisional rules.
---

# Add a reference

Format and what to measure: `references/README.md`. Learning rules: `docs/learning-loop.md`.

1. **Capture first, verbatim**: the link, the user's words about what they like, the moments they point at, the channel
   it should inform (ask if unclear: one of ours, or all).
2. **Get what can be measured**: a timed transcript (the user may give one), a 480p copy or frames in Drive / `.cache`
   (respect the site's terms; YouTube pages are not scraped: ask the user for the file or timestamps), screenshots of
   pages with `python -m editor shot <url> --out <png>`.
3. **Measure** by kind (pacing, picture, sound) and look at the key frames yourself. Numbers, not adjectives.
4. **Write** `references/<kind>/<yyyy-mm-dd>_<slug>.md` in the entry format.
5. **Extract recipes**: anything reusable becomes a `library/catalog.json` entry with `kind: "example"` or `"preset"`,
   `status: "trial"`, evidence pointing to the reference.
6. **Propose rules**: update the channel bible (or `docs/`) marked provisional, with the reference as evidence. Tell the
   user in a few lines what you measured and what you would do differently because of it.
7. Commit and push.
