# Library: curated reusables

What worked, kept so it can be used again; what failed, kept so nobody brings it back blindly. The user: "reusables that
worked, removing reusables that maybe didnt work after all ... a curated examples library ... as inspiration to pull
from when creating stuff, or trying to one shot stuff". The catalog is in git (`catalog.json`); the files themselves
(textures, sounds, footage, project files) live in the user's Drive, or in this repo when they are code.

## Entry (`catalog.json`, a list)
```
{ "id": "kind.short-name",             kind: method | recipe | technique | code | tool | preset | asset | example
                                       | pipeline | skill | plugin | mcp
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
                                        the technique card fields (below), for picture and sound techniques
  "trust": "...", "for": [], "setup": "...", "learned": "...", "source": "...", "ref": "..."
                                        borrowed only (below: borrowed skills and tools)
}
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
- `cost`: time and GPU or compute units per run, measured on our job (the ledger), and where it runs fastest. A tool
  that cannot meet `docs/speed.md`'s budget for its job is not `proven`.
- `models`: each model with its licence, noted in one line (what it limits: usually hosting or selling the model).
- `fails_when`: the known failure modes and what to do then.
- `knobs`, `function`, `when`, `avoid`, `adapt`: the same card as a technique.

Status works as for any reusable: `trial` until the user approves a round that used it, then `proven`, `retired` with
the reason. Improvements to it go through `improve/backlog.json`; `selftest` checks that every code path an entry names
still exists.

## Sources (`sources.json`): where material comes from
Every source we have used or vetted:
- licence terms (read on the source's own terms page at the version used, never assumed, and never carried over from
  memory or a conversation summary: lesson 53);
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

## Borrowed skills and tools (`skills/`)
Ready-made skills, plugins, MCP servers and tools from other makers, taken when a task needs them (skill `borrow`,
`python -m editor borrow`). The user (2026-12-03): "if it didnt work or i dont like a result produced with help of a
skill/plugin the brain used, then the brain decides to discard or improve it or engineer new solution."

**Why the care.** Published skills are a known attack route. Snyk's ToxicSkills audit (February 2026) found 76
malicious payloads, and critical issues in 13.4 % of 3,984 public skills; Unit 42 found malicious skills that had passed
antivirus screening. A skill is instructions an agent follows with the user's access, so it is read like code before
anything of it runs, and taken only from makers with a reputation. Scanners give a second opinion, never the verdict.

**Three ways to take one** (`python -m editor borrow adopt`):

| way | when | what is kept |
|---|---|---|
| a copy | a free licence (MIT, Apache-2.0, BSD, ISC, MPL-2.0, CC0, CC BY) and we want the whole skill | `skills/<name>/`: the maker's files, licence and NOTICE, and `PROVENANCE.json` |
| from its source | an MCP server, plugin or tool that runs on a machine (any licence: we run it, we do not ship it; its licence noted) | the catalog entry: source, pinned commit, `setup` (how, on which machine) |
| learned from | no licence, one we cannot copy, or one good idea in a big package | the catalog entry: source, pinned commit, `learned` (what we took, where it went) |

**`PROVENANCE.json`** (a copy): `source`, `path`, `ref` (the pinned commit), `fetched`, `licence`, `trust`, `screened`,
`stop_signs` with `cleared` (why each is fine), `left_out` (media not copied) and `changes`.

**Our changes to a copy.** Each one is a `changes` row `{date, file, what, why}`, and the changed file carries the line
`Changed by the studio brain, <date>: <what>` (Apache-2.0 asks modified files to say so; `selftest` checks the line).
`python -m editor borrow check` shows what the maker changed since our version, next to what we changed.

**Catalog fields.** Besides the usual ones: `kind` (skill, plugin, mcp, tool), `trust` (official: the tool's own
maker, Anthropic, Google, OpenAI; community: well known and kept up), `licence`, `for` (task words, which
`python -m editor improve --for` matches), and `setup` or `learned` for the two ways that copy nothing. Status works as
for any reusable: `trial` until the user approves a round it helped make.

**Using one.** Only our own skills (`.claude/skills/`) are offered to an agent in every session; a borrowed one is read
from `skills/<name>/SKILL.md` when a task calls for it, so it costs nothing until then. Its rules yield to ours: the hard
rules, the channel bible, the user's taste. `selftest` checks every copy for its source, pinned commit, licence file,
catalog entry and the open Agent Skills spec.
