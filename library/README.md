# Library: curated reusables

What worked, kept so it can be used again; what failed, kept so nobody brings it back blindly. The user: "reusables that
worked, removing reusables that maybe didnt work after all ... a curated examples library ... as inspiration to pull
from when creating stuff, or trying to one shot stuff". The catalog is in git (`catalog.json`); the files themselves
(textures, sounds, footage, project files) live in the user's Drive, or in this repo when they are code.

## Entry (`catalog.json`, a list)
```
{ "id": "kind.short-name",             kind: method | recipe | technique | code | tool | preset | asset | example
  "name": "...", "what": "one line",
  "status": "proven" | "trial" | "retired",
  "domain": "voice" | "picture" | "sound" | "workflow",
  "channels": [],                      empty = all channels
  "where": "repo path, Drive id or URL",
  "licence": "...", "credit": "...",   assets only: exact licence and credit line
  "evidence": [ {"project", "round", "result", "words"} ],
  "used_in": [ {"project", "channel", "date", "how it was adapted"} ],
  "retired_because": "...",             retired only
  "function": "...",  "when": "...",  "avoid": "...",  "knobs": "...",  "adapt": "...",  "pairs_with": "..."
}                                       the technique card fields (below), for picture and sound techniques
```
**Technique cards** (every picture or sound technique, and every practice drill that passes): what it does for the
viewer (`function`, for example a reveal, a jump in time, scale, emphasis, tension or release); `when` to use it;
`avoid` (when not to, and how often at most); its `knobs` and their safe ranges; how to `adapt` it to a project's look
(palette, grain, type, easing, speed); `pairs_with` (sound, pacing) and what it clashes with. Choose techniques by
*function* for the moment, then tune them to the project's look grammar (`practice/README.md` → one hand).
- **proven**: the user approved it in a round (cite it). **trial**: not judged yet, or judged only on a test clip.
  **retired**: failed or the user turned away from it; the entry stays with the reason.
- **examples** are things other creators did that the user liked (from `references/`), filed as ideas to adapt.

## Anti-template rule
YouTube flags content that looks templated, and the user wants "intentional choreography" per topic. So:
1. A reusable is a **recipe, not a stamp**: adapt it to the topic, the script and the moment every time (colours, type,
   motion, timing, sound), and log how in `used_in`.
2. Before using a picture or sound reusable, read its `used_in` for this channel: never the same piece unchanged in two
   consecutive videos; no signature move more than once per video unless the channel bible says it is a recurring
   segment.
3. Voice methods (cleaning, chain, stretch) are exempt: they are invisible craft, not style.

## Pipelines (methods we engineered, kept ready to run)
A pipeline is several tools chained for one job, for example a 2.5D asset from a photo: segmentation, depth and
inpainting on Colab, then layers and a camera move. Once one has worked on a real moment it becomes a catalog entry
(`kind: "pipeline"`) so the next video runs it in minutes instead of rebuilding it:
- `where`: the code, with **one command** to run it (`python -m editor.<tool> …`, `colab/<tool>_job.py`).
- `inputs` / `outputs`: what goes in and what comes out (formats, sizes).
- `cost`: time and GPU or compute units per run, measured (the ledger).
- `models`: each model with its licence (commercial use on YouTube checked).
- `fails_when`: the known failure modes and what to do then.
- `knobs`, `function`, `when`, `avoid`, `adapt`: the same card as a technique.

Status works as for any reusable: `trial` until the user approves a round that used it, then `proven`, `retired` with
the reason. Improvements to it go through `improve/backlog.json`; `selftest` checks that every code path an entry names
still exists.

## Sources (`sources.json`): where material comes from
Every source we have used or vetted:
- licence terms (read on the source's own terms page, never assumed);
- attribution;
- whether commercial use is allowed;
- access: none, an API key (`api_key:<ENV>`), manual, through Antigravity, or `python -m score.libs`;
- quality, what it is best for, what to avoid, where it was used, and its status.
- **By need, not by habit.** Before searching for material, read the sources for that kind (photo, footage, texture,
  sound, font, map data …) and start with the best fit. Prefer real archive and the user's own material; stock is
  for what nothing else can show (lesson 41).
- **New sources.** A good source found during research is added the first time it is used or vetted, with its licence
  checked; status `candidate`, then `trial`, then `proven`.
- **Keys at the moment of need.** When a task needs a source that wants an API key this machine lacks, ask the user
  then, not before (`docs/environment.md` → credentials):
  - Claude: `request_credential`, so the key is never typed in chat;
  - elsewhere: `.env`.

  The doctor lists the keys it knows (`editor/doctor.py → CREDS`), and `selftest` checks that every `api_key:` source
  is in that list.
