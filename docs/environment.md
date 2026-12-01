# Environment: any machine, any agent

The repo must work the same in a Claude cloud session, on the user's computer, in another agent (Antigravity, Gemini
CLI, Codex) or in Google Colab. Everything needed to rebuild a project is in git (decisions, data, code) or in the
user's Drive (media); everything else is a cache.

## Setup
```
bash setup.sh                 # Linux / macOS / WSL. Idempotent. Python deps, CPU torch, skills link, then the doctor
python -m editor doctor       # what this machine can do, what is missing, how to provide it (--online probes APIs)
python -m editor status       # every project's stage and next step
```
- Python 3.10+, `ffmpeg`/`ffprobe`, `git`; Node 20+ for the picture stage (Remotion) and desk checks. A virtualenv is
  fine (`python3 -m venv .venv && . .venv/bin/activate` before `setup.sh`).
- Pinned versions (`requirements.txt`) reproduce Ma-Indar's voice renders. torch/torchaudio come from the CPU index
  (`download.pytorch.org/whl/cpu`; the PyPI wheels pull CUDA, gigabytes). The first `pacer align` downloads the MMS
  aligner model (1.2 GB) to `~/.cache/torch/hub/checkpoints/`.
- Agents: Claude Code reads `CLAUDE.md` (which imports `AGENTS.md`) and `.claude/skills/`; Antigravity, Gemini CLI and
  Codex read `AGENTS.md`; Antigravity finds skills in `.agents/skills/` (a link to `.claude/skills/`; if an agent does
  not follow links, copy the folder).

## Credentials (ask only for what the next step needs)
Never in git, chat or commit messages. Two ways to provide them:
1. **A local `.env` file** at the repo root (git-ignored), `KEY=value` lines. The doctor and the tools read it.
2. **In a Claude cloud session**, a network secret for the API's host (the `request_credential` tool): the proxy adds the
   key to requests to that host, for this environment's future sessions too. `doctor --online` checks it works.

| variable | unlocks | where to get it |
|---|---|---|
| (Drive sign-in) | takes, renders, assets, deliveries | `gcloud`, below |
| `PEXELS_API_KEY` | stock video and photos (free, no attribution required) | pexels.com/api |
| `PIXABAY_API_KEY` | stock video, photos, music, sound effects | pixabay.com/api/docs (signed in) |
| `FREESOUND_API_KEY` | CC sound effects and ambiences | freesound.org/apiv2/apply |
| `ELEVENLABS_API_KEY` | optional: generated music / SFX | elevenlabs.io → API keys |

## Google Drive
Inputs, archive, assets and deliverables live in the user's Drive; `project.json → drive` holds the folder ids.
- **Cloud container** (signed in once per container, by the user):
  1. `mkfifo /tmp/code.fifo; exec 3<>/tmp/code.fifo` then, in the background,
     `gcloud auth login --enable-gdrive-access --no-launch-browser < /tmp/code.fifo > /tmp/auth.log 2>&1`.
  2. Give the user the URL from `/tmp/auth.log`; they sign in and paste the code; `echo '<code>' > /tmp/code.fifo`.
  3. **Quirk**: Claude cloud presets `CLOUDSDK_AUTH_ACCESS_TOKEN` to a proxy placeholder that Drive rejects (401). Get
     the real token without it: `env -u CLOUDSDK_AUTH_ACCESS_TOKEN gcloud auth print-access-token` (`pacer/drive.py`
     does this).
- **Own computer**: `gcloud auth login --enable-gdrive-access` (opens the browser). **Colab**: `drive.mount`.
- `--enable-gdrive-access` grants full Drive scope (gcloud has no read-only option): say so to the user; read only the
  project's input folder, write only to its output folder. After an upload, list the target folder (lesson 23).

## Drive layout (set up by the agent at the first Drive sign-in; the user does not need to maintain it)
```
Studio/
  channels/<channel>/<project>/input/     the user drops script, take, transcript export here
  channels/<channel>/<project>/output/    renders, previews, deliveries (versioned subfolders)
  library/{footage,photos,textures,sounds,music,fonts,luts,models}/   curated assets, catalogued in library/catalog.json
  references/                             copies of reference videos or audio the user wants measured
```
Folder ids go into `project.json → drive` and `library/catalog.json`. Existing projects keep their folders (Ma-Indar's
are under `rvc_project/…`); move nothing without asking.

## Assets: where to find them, how to log them
Log every asset when it is downloaded: source URL, author, licence, credit line, Drive id (`library/catalog.json` for
reusables, the project's asset list for one-offs). Check the licence of each item, not of the site.
- **Public domain and CC archives** (no key): Wikimedia Commons (licence per file, API), Openverse (search across CC
  sources, API), Internet Archive (rights vary per item), NASA images and video (generally not copyrighted; logos and
  identifiable people have limits), Library of Congress and the US National Archives (rights statement per item),
  Europeana. Prefer original-resolution files.
- **Stock**: Pexels, Pixabay (APIs above). No attribution required, but log them anyway.
- **Sound**: Freesound (each file is CC0, CC BY or CC BY-NC: no NC on monetised videos), Pixabay sound effects, the
  YouTube Audio Library (manual download).
- **Music**: see `docs/sound/` before choosing anything (what the user rejected).
- **The user's curated assets** (textures, sounds, footage) live in a Drive library folder; the catalog points to them.

## Screenshots and browsing
Playwright with Chromium (preinstalled in Claude cloud: `require('playwright')`, no install). Elsewhere:
`npm i -g playwright && npx playwright install chromium`. `python -m editor shot <url> <out.png>` takes a full-page
screenshot (references, layouts, a creator's page). Pages that refuse automated access (403) are noted, not forced.

## Rendering
- **Here** (4 CPU cores in a cloud session): voice stage and 480p previews are fast (below). Measure the first real
  picture render before moving it.
- **Colab** (planned with the first real project; the user named an L4 GPU): notebooks in `colab/` that mount Drive,
  clone this repo, run one step and write to Drive. Remotion draws each frame in headless Chrome: a GPU mostly helps
  WebGL/3D-heavy compositions and hardware encoding, while plain 2D motion graphics scale with CPU cores. Decide per
  project with a timed test, then record the numbers here.

## Costs measured
Voice (4 cores, 10.5 min take): analyze 2 s · align 2.5 min · prepare 10 s · render ~20 s · chain ~15 s · audio round
~20 s. Video desk round for a 72 s clip: 12 s (preview, filmstrip, waveform). `setup.sh` on a warm container: 30 s.
