---
name: add-reference
description: File something the user admires as a reference - when the user shares a video, a channel, a transcript, a scene, a shot, a picture, a piece of code, a sound or a link, or says they dropped something in the Drive inbox ("check the inbox") and says they like its pacing, editing, visuals, music or sound design ("look at this", "I like how they...", "reference", "inspiration"). Records their words, measures what can be measured, extracts recipes into the library and proposes provisional rules.
---

# Add a reference

Format and what to measure: `references/README.md`. Learning rules: `docs/learning-loop.md`.

1. **Capture first, verbatim**: the link, the user's words about what they like, the moments they point at, the channel
   it should inform (ask if unclear: one of ours, or all). Several at once: `python -m editor inbox` classifies and orders
   them; file and measure all of them in one pass, and learn rules from the set (one reference is a data point).
2. **Get what can be measured** (`references/README.md` → getting the material): files in `Studio/inbox/` on Drive,
   a timed transcript, a 480p copy or frames, page screenshots (`python -m editor shot <url> --out <png>`), code read
   directly. YouTube goes through Antigravity (`agy` on the Studio, or directly when you are Antigravity). A platform
   that needs a login: ask for the file in the inbox, do not fight the site. Move filed material from the inbox to
   `Studio/references/`. Measure at the smallest size that answers the question (`docs/speed.md` → each kind of work).
   If the user wants a specific *technique* learned ("can you do this?", "replicate"), it is also a practice drill:
   skill `practice`.
3. **Measure** by kind (pacing, picture, sound) and look at the key frames yourself. Numbers, not adjectives.
4. **Write** `references/<kind>/<yyyy-mm-dd>_<slug>.md` in the entry format.
5. **Extract recipes**: anything reusable becomes a `library/catalog.json` entry with `kind: "example"` or `"preset"`,
   `status: "trial"`, evidence pointing to the reference. Also the *moves*: how each shot arrives, the camera, its ease, the
   sound at the cut, with numbers from the frames: a `craft.*` card (`docs/direction.md`), not only pacing figures.
6. **Propose rules**: update the channel bible (or `docs/`) marked provisional, with the reference as evidence. Tell the
   user in a few lines what you measured and what you would do differently because of it.
7. Commit and push.
