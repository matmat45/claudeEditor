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

## Sign-ins and how long they last
The agent handles the services; the user only signs in when asked (the user, 2026-12-01: "you handle my google drive
using gcloud, google colab, any sites that need api ... I can authenticate you signing in").
- **API keys** (Pexels, Pixabay, Freesound, ElevenLabs …): saved once and kept. In Claude cloud, a network secret on the
  environment (`request_credential`; every future session of that environment has it); elsewhere, `.env`.
- **Google sign-ins** (Drive through `gcloud`, the Colab CLI, the Antigravity CLI) are OAuth logins stored on the
  machine. They last as long as the machine: on the user's computer or a persistent cloud machine (lightning.ai),
  for good; in a Claude cloud session, while its container lives (a resumed session often keeps it), and a new
  container asks again (a link and a code, ~30 s per service). Making them survive new containers means saving the
  login's refresh credential as an environment variable that the session restores at start; it is then stored in plain
  text in the user's personal environment and readable by any code those sessions run, so it is the user's call
  (not set up as of 2026-12-01). Service accounts are not an option for a personal Drive (they have no storage quota for
  uploads).
- **Colab in Claude cloud sessions** (the user approved, 2026-12-01: "about the colab sign in, sure, do it"): the sign-in
  is kept on the user's Studio (`~/.config/claude-colab/`, mode 600; it travels once through the bridge's transfer
  folder and that copy is deleted). It can only be fetched through Drive and only while the Studio is running: the
  Studio is not woken for it (that took 3.5 min on 2026-12-03 and still failed). Otherwise Colab asks with its own link.
- **The first command of a working chat**: `python -m editor ready [<p>]` (lesson 57). It reads what the project's
  next step needs (picture, sound and mix: Drive and Colab; voice: Drive), checks each, and on a fresh machine starts
  every missing sign-in at once and prints the links. The agent gives the user all of them in its first reply, before
  reading notes or building, and finishes each with `python -m editor ready <p> --code drive=<code>` (or `colab=`).
  With Drive in, it fetches the project's working files in the background (`python -m editor kit <p>`). Exit code 0
  means ready; nothing is built until it is (never a workaround with a lesser copy: lesson 56). In a Claude cloud chat
  it covers the Studio too: Lightning's sign-in with the others, a stopped Studio started in the background, and
  `ready --studio` waits for it (88 s from Pending in the test) and checks its bridge and the Antigravity CLI on it.

### Which machine am I on (the user, 2026-12-01: "the studio workflow is unique to you")
`python -m editor doctor` prints it on its first line. It reports one of:
- `claude-cloud`: a Claude Code cloud container;
- `lightning-studio`: the user's Studio;
- `persistent`: anything else, such as the user's computer.

It also prints which agent features apply: Claude's artifacts, or the local desk.
- **A Claude cloud session** (fresh container each time, network limited): the Studio bridge, the Studio's Antigravity
  CLI, and the Colab sign-in copy on the Studio exist for this case only.
- **A persistent machine** (doctor: `lightning-studio` for the Studio itself, `persistent` for the user's computer or any
  other lasting server): no bridge and no sign-in copies. Run everything here: `bash setup.sh`, sign in once per service (it lasts), call Colab, Drive and
  YouTube directly. When the agent *is* Antigravity, Hydrogen work is done directly, not through `agy -p`. On a desktop
  the Colab CLI uses the system keyring (`editor/colab_gpu.py → file_keyring()`).
  - **Review Desks**: `python -m editor desk serve <p>` (`docs/desks.md`); claude.ai artifacts are Claude-only.
  - **Score libraries**: `python -m score.libs` once (about 7 GB; the Studio already has them).
  - **Skills**: Antigravity reads `AGENTS.md` and `.agents/skills/` (verified in its docs, 2026-12-02);
    `.agents/skills` is a link to `.claude/skills`. A Windows checkout without symlink support turns the link into a
    small text file. `bash setup.sh` (Git Bash or WSL) or `python -m editor selftest --fix` replaces it with a copy, and
    `selftest` reports any drift between the two.

## Google Drive
**Drive quota** (found 2026-12-02): the `gcloud` sign-in uses Google's shared OAuth client, so Drive's "Queries per
minute" quota is shared with every gcloud user. At busy moments calls fail with 403 "Quota exceeded". `pacer/drive.py`
backs off and retries (2–32 s); the bridge polls less often as a command runs longer. The lasting fix is a Google Cloud
project and OAuth client of the user's own: the quota becomes theirs alone. That is the user's call
(`improve/backlog.json` → workflow.own-drive-quota).

**Own client (the user agreed 2026-12-02: "yes sure")**: `pacer/drive_auth.py`. Once signed in, every Drive call on
that machine uses the user's own quota.
- **The user's part**, about 5 minutes, at console.cloud.google.com, signed in with their Google account:
  1. Create a project (for example "Tarik Studio").
  2. *APIs & Services → Library*: find **Google Drive API** and press **Enable**.
  3. *Google Auth Platform* (the OAuth consent screen): **Get started**. Enter an app name and a support email (theirs).
     Audience: **Personal** if it is offered (only their account; no review, no warning, no expiry). Otherwise
     **External**, then *Audience* → **Publish app**. In "Testing" a sign-in expires after 7 days; once published it
     does not, and the sign-in shows Google's "unverified app" screen once (Advanced → continue), which is expected for
     a personal tool.
  4. *Clients* → **Create client** → type **Desktop app** → **Create** → **Download JSON**.
  5. Drop that JSON file in the Drive inbox and say so in chat. The agent files it privately on the machine; the user
     can delete the Drive copy afterwards.
- **The agent's part**:
  1. Fetch the JSON (gcloud still works for that), then run
     `python -m pacer.drive_auth start --client <json>`, which prints a link.
  2. The user opens it and approves. The browser then lands on a page that cannot load (`127.0.0.1`): that is
     expected. The user copies that page's address into chat once; it is a one-time code, useless without this
     machine's PKCE secret.
  3. Run `python -m pacer.drive_auth finish "<address>"`.
  4. Then sign in the Studio the same way, by copying `~/.config/claude-drive/` there through the bridge, and switch
     `bridge/studio_bridge.py` and the inbox scout to it. The scout already uses `pacer/drive.py`; the bridge needs the
     same three lines in its `token()`.

  `python -m pacer.drive_auth status` says which sign-in is in use.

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

## Drive layout (built 2026-12-01; ids in `studio.json`, per project in `project.json → drive`)
The single source of truth for what each top-level item is for is `editor/studio_layout.py`. The READ ME is generated
from it (`python -m editor.studio_layout write`), and the doctor compares it with what is really in Drive at every
session start (2026-12-02: `bridge/` and the scout link had been added without updating the READ ME).
```
Studio/
  READ ME                                 the user's guide to this layout (a Google Doc, generated from editor/studio_layout.py)
  inbox/                                  USER: the one hand-over (takes, scripts, references, assets); the agent empties it
  Inbox scout link                        USER: the private link to the inbox scout (a Google Doc the agent rewrites)
  channels/<Channel Name>/<project>/input/     agent: the user's take, script, transcript, moved from the inbox or linked
                                                 (Ma-Indar: links to the originals in rvc_project)
  channels/<Channel Name>/<project>/final/     agent: the finished video, for the user to upload
  channels/<Channel Name>/<project>/versions/  agent: every round's previews, versioned, never overwritten
  channels/<Channel Name>/<project>/work/      agent: working files the picture kit rebuilds from; kept (editor close asks first)
  library/{footage,photos,textures,sounds,music,fonts,luts,models}/   agent: curated assets (catalogued in library/catalog.json)
  library/tools/                          agent: heavy setups for GPU machines (editor/toolcache.py, library/toolcache.json)
  references/                             agent: reference material the user sent, filed
  looks/                                  agent: the looks catalogue (stills and notes), created with the first look kept
  practice/                               agent: practice drills' media, created with the first drill that needs it
  bridge/                                 agent: the Studio bridge (Claude cloud ↔ the user's Studio); each transfer copy
                                          is deleted once used, older leftovers pruned (editor/bridge.py → prune)
```
Projects sit under their channel's folder so the user sees the same grouping as the repo (`channels/`); a project
without a channel yet sits in `channels/_unassigned/` and is moved (`drive.move`, ids stay valid) when the channel is
named. Channel folder ids: `studio.json → channel_folders`.
The user's one rule (in the READ ME): never delete or rename inside Studio; ask in chat instead. Existing folders outside
Studio are linked with Drive shortcuts, never moved. A new video's folders and its hand-over:
`python -m editor.studio_layout project <slug> --channel <c> <items>` (inbox items moved, other files linked; ids into
`project.json → drive`). Helpers: `pacer/drive.py` (`mkpath`, `shortcut`, `write_doc`, `upload`, `ls`, `move`).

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
`npm i -g playwright && npx playwright install chromium`. `python -m editor shot <url> --out <out.png>` takes a full-page
screenshot (references, layouts, a creator's page). Pages that refuse automated access (403) are noted, not forced.

## Colab (GPU work, driven by the agent)
The user (2026-12-01): "utilize what we have to the fullest, for a fast workflow ... make sure when you finish a job that
requires to shut it down, because it consumes compute units when idle ... you can run up to 3 instances at once ... a
certain gpu might not be available, but you need to keep trying if waiting for is worth it more than taking the lesser".
2026-12-03, after round 8 tried each GPU once and then rendered on the CPU: "usually its just temporary unavailable,
especially for T4 and L4" and "i cant weight an hour just to preview one minute" (lesson 57).

- **Tool**: Google's official Colab CLI (`colab`, PyPI `google-colab-cli`, Apache-2.0; v0.8.0 tested). `bash setup.sh`
  installs it with `keyrings.alt` (a file keyring: containers have no system keyring; `editor/colab_gpu.py` sets
  `PYTHON_KEYRING_BACKEND=keyrings.alt.file.PlaintextKeyring`).
- **Sign-in** (once per machine): run `colab usage`; it prints a Google link and waits for a code. Give the user the
  link, they paste the code in chat, feed it to the waiting process (a fifo works). Scopes: Colab, Drive (files it
  creates), Cloud. The token stays in `~/.local/share/python_keyring/` on that machine only.
- **Heavy setups are kept in Drive** (`python -m editor.toolcache`, the user's request, 2026-12-03): what a fresh GPU
  machine would spend minutes making or downloading (compiled kernels, model weights, built wheels) is kept in
  `Studio/library/tools/`, listed in `library/toolcache.json` with the versions it fits and its measured gain, and sent
  with the next job (`toolcache.get`), which uses it only when its machine matches. Kept only when Drive beats remaking it
  (Drive → Colab ~48 MB/s). First item: `gsplat-kernels` (SHARP's renderer, 782 s of compiling; the SHARP part 993 s →
  407 s). Any GPU provider can take the same files.
- **Batch the stills of a video in one job**: a machine's fixed costs (queue, installs, model load, first-render
  set-up: 3-6 min) are paid once; each further SHARP move then costs ~1 min (63 s for 193 frames on a T4), each layered
  photo ~8 s. `still_motion` takes many photos and moves in one params file.
- **Asking for a machine** (`colab_gpu.Ask`, 2026-12-03): the kinds a job can use are asked **side by side, again and
  again** (builds: T4 and L4, first come; models: L4 and T4; `big-model` adds an A100, never builds: it adds nothing
  there). Colab answers 503 after ~30 s when it has no machine; the next try follows 5 s later. A detached asker never
  kills a request half-way (that can bring a machine nobody knows) and stops a machine that comes after the race.
- **Builds race this machine's CPU** (`editor/plates.py → race`): asking starts with the build; the packed job (draft
  size) also starts here on the CPU; a GPU that comes in time runs it too; the first finished wins, the other stops
  (full-size builds start the CPU after 10 min without a GPU). A progress line every 30 s says what each is doing. A
  GPU run silent for 5 min is stopped and the job asked once for another machine (the build stamp says what happened).
- **The render farm** (`editor/farm.py`): `docs/speed.md` → Routes.
- **A job that never starts** (an exec hung 20 min, unnoticed): it first writes `/content/claude/started_<mark>`; at
  1 min `run_job` checks it (`colab ls`), resends twice, then fails and the CPU run carries the build.
- **Driver**: `editor/colab_gpu.py`. `with gpu('model') as (name, kind)` waits for a machine (Ask) and **always
  stops it** when the block ends, also on failure; at most 3 machines at once; `run_job` packs a folder,
  uploads it, runs a script on the GPU and fetches `out/`. `python -m editor.colab_gpu usage | sessions | sweep` —
  `sweep` stops anything left running; the doctor lists running machines, and `strays` counts machines on the
  account with no name here (the user's own notebook in a browser, or one a crashed build lost: never stopped blindly).
- **Warm window for builds** (the user, 2026-12-02: "yes" to keeping a GPU for up to 5 min between back-to-back
  builds). After a `draft` or `render` job the machine is kept for `WARM_S` (300 s), and the next build in that window
  reuses it (`claim`). Model jobs (L4/A100) still stop at once. Two guards stop it:
  - **A detached reaper here** (`python -m editor.colab_gpu reap`) stops the machine when the window ends, unless a
    build has claimed it.
  - **A watchdog thread in the machine's own kernel** releases the machine (`google.colab.runtime.unassign()`) once its
    lease is older than `WARM_S` + 60 s. A job marks `/content/.busy` while it runs (the watchdog gives up after 45 min
    of busy), then renews the lease when it ends. This covers a cloud container that disappears: nothing on the user's
    account stays billed.

  A reused machine's job folder is cleared before each job. `python -m editor.colab_gpu warm` lists warm machines.
  `CLAUDE_COLAB_WARM_S` changes the window (tests only).
- **GPU choice** (`POLICIES`): for builds a T4 and an L4 are both right (History), so the first that comes is taken.
- **Three machines at once** (the user: "you decide the best"): a build asks with two of the slots; splitting one build
  pays for 1080p finals and model batches, not drafts (backlog `workflow.parallel-machines`, before the first final).
- **Machine**: L4 runtime = 12 vCPUs, 52 GB RAM, NVENC (h264/hevc/av1), torch 2.14 (CUDA), OpenCV 4.14 preinstalled.
- **Drive on a Colab machine** without a sign-in link: `run_job(..., drive=True)` hands the job a short-lived Drive token
  (about an hour) from the driving machine and `colab/drive_io.py` (`get`, `put`, `ls`) uses it: ~48 MB/s, far faster
  than `colab upload` from a cloud session, so large inputs go Drive → Colab directly. `colab drivemount` is not used
  (a browser consent on every new machine). Same Drive rules as everywhere (read input, write the output folder).
- **Plain runtime**: `gpu((('CPU',), 5))` for I/O-only jobs (download, transcode); ready in 4–10 s.
- **Big job packages go through Drive** (`colab_gpu.BIG_MB`, 30 MB; Colab's upload refused 81 MB): the package goes to
  the bridge's transfer folder, the machine fetches it, the copy is deleted; the fetch retries.
- **Picture builds**: `python -m editor.plates <spec> --draft --gpu` (below, Rendering). Each new open-source tool gets
  a script under `colab/` and a library entry (`AGENTS.md` → extending the toolbox).

## The inbox scout (on the Studio; `editor/scout.py`)
The user's tool for preparing inbox items (2026-12-02): paste a link or upload a file, mark it on the desk, press Send.
- **Runs** on the Studio from `~/work/scout/app` (a copy of the repo), port 8770, items in `~/work/scout/items`.
  `~/work/scout/start.sh` starts it, and `.lightning_studio/on_start.sh` calls that script on every Studio start.
  Update it with `python -m editor.scout deploy` (Claude cloud, through the bridge). On a persistent machine, run
  `python -m editor.scout serve` from the repo.
- **The link while Lightning's plugins are locked (the user's choice, 2026-12-02)**: Lightning's + menu showed
  "temporarily unavailable", its API refuses ports, and its own port view (`…/studios/<studio>/web-ui?port=8770`) stayed
  blank. Claude's safety check first stopped a public link as the user's decision; the user then chose it ("I plainly
  allow you to setup for me the one-command link").
  - `bash ~/work/scout/link.sh` in the Studio's terminal opens a Cloudflare quick tunnel: a free public address,
    random and new each time. It starts the scout if needed.
  - The full private link is printed in the user's terminal and written to the Drive doc. An agent running it sees
    only the address, never the key. Every request still needs the key.
  - The link closes with the scout after 15 unused minutes.
  - Cloudflare refuses request bodies over 100 MB, so uploads go in 32 MB pieces (a 68 MB video tested).
  - A scout started with `--no-key` refuses a public link.
- **Opening it without the tunnel**: Lightning's API cannot open port 8770 (`add_ports` and `list_ports` answer 403: its
  lockdown, 2026-12-02), so the user adds it in the Studio's own screen: a ports plugin in the side panel ("Port viewer",
  "Ports", "Custom port"), or the VS Code PORTS tab → Forward a Port → 8770. The scout uses relative paths only, so
  path-based proxies (`…/proxy/8770/`) work too.
- **Access**: such an address may be public, so the scout needs a key (`~/.config/claude-scout/key`, mode 600). The key
  and the steps are in the user's Drive, `Studio/Inbox scout link`, written by the Studio itself: the key never passes
  through chat, git or logs. The browser keeps it in a cookie for a year. On the user's own computer the scout listens
  on localhost only and needs no key (`python -m editor.scout serve --host 127.0.0.1 --no-key`, then
  http://localhost:8770).
- **Keeping it current**: `deploy` and `install` write a version stamp (`~/work/scout/VERSION`, a hash of its files).
  `python -m editor doctor` compares it with the repo when the Studio is awake (never waking it). When it is out of
  date: `python -m editor.scout deploy` from a Claude cloud session, or `python -m editor.scout install` on the Studio
  itself (Antigravity).
- **Sleep**: a listening server keeps a Lightning Studio awake (the Studio stayed up 25+ minutes with the scout
  running), so the scout leaves after 15 idle minutes and starts again with the Studio. If the Studio is awake but the
  scout has gone, run `~/work/scout/start.sh` (or ask the agent).
  - **What counts as use**: only requests with the key, and not the pages' own polling. An open desk asks for new notes
    every 1.5 s, and scanners find public links, so a forgotten tab or a bot used to keep the Studio awake (an hour
    on 2026-12-02).
  - **The IDE tab counts too**: the Studio's open VS Code tab (the terminal used for `link.sh`) keeps it awake by
    Lightning's own rules. Once the link is copied, close that tab.
- **Links**: yt-dlp, with no cookies, no logins and no bot-check workarounds. YouTube and Shorts were tested
  2026-12-02 (a 41 s video was ready in about 60 s). Facebook reels, Instagram and TikTok go through yt-dlp's own
  support, untested yet. When a site refuses, the tool asks for the file.
- **Send**: the package is built once and the upload retries a busy Drive every minute; a second Send only uploads.
  The full flow was tested on the Studio into a test folder (which was deleted afterwards).

## Antigravity CLI (delegation, when the session is not Antigravity itself)
The user's Antigravity CLI (Google sign-in) gives access to Gemini models: image generation, and fast models such as
Gemini 4 Hydrogen (confirmed in the Antigravity app, Nov 2026; check `/model` in the CLI) for bulk labour: tagging and
describing footage, transcribing, sorting asset searches, drafting shot lists to be refined. The orchestrating agent
keeps the creative calls (taste, pacing, choreography) and checks everything delegated before it reaches the user.
When the session *is* Antigravity, do the same work directly; nothing in this repo requires a particular agent.

### Hydrogen on the Studio (verified 2026-12-01)
- `agy` 1.5.21 on claudeArm, signed in with the user's Google AI Pro account ("generous quota, especially hydrogen").
  `agy models` lists Gemini 4 Hydrogen / Carbon / Neon (low…xhigh), Orchestrators, Claude Opus/Sonnet 5.5.
- Gemini 4 Hydrogen (model card, Nov 2026): text, image, **audio and video input**, 1M-token context (~45 min of video with
  sound per request), made for fast agentic execution and as a sub-agent. It watches and listens to a local mp4 when
  told to open it with its file viewer and not to run shell commands (headless mode soft-denies commands).
- Headless: `agy --model gemini-4-hydrogen-high -p "<prompt>" --output-format json --json-schema '<schema>'` → the
  envelope's `structured_output`. Separate `agy -p` processes run in parallel: at most the cores minus one (6 on the
  Studio's 4 cores stalled it: lesson 65).
- Cost of a look: a 40 s 480p clip ≈ 27k input tokens, ~90 s wall time. 5-minute pieces stay far below the context.
- Use: `editor/hydro_refs.py` (reference shot logs + moments to study), copied to the Studio's `~/work/`.

- Tools in headless `agy` (1.5.21): web search/read, a browser, `view_file` (images and video), `run_command`,
  subagents, and **`generate_image`** (via the built-in `image-generator` subagent: Nano Banana; 1376×768 JPEG for
  16:9, ~8 s; up to 14 reference images through `ImagePaths`; saved under `~/.gemini/antigravity-cli/brain/<conv>/`;
  no output-path option). 2K/4K needs the Gemini API directly (a key through `request_credential`). Commercial use on
  monetised YouTube is allowed; SynthID is embedded; realistic synthetic scenes need YouTube's disclosure box.
- **Permissions in headless mode**: shell commands are refused unless allowed. Pass exact allow-rules per job:
  `--settings '{"permissions":{"allow":["command(yt-dlp)","command(ffmpeg)",...]}}'` (verified 2026-12-01) and tell the
  job in its prompt which commands it may use, one per call (no `&&`, pipes, `cd`, scripts). Never
  `--dangerously-skip-permissions` (refused here as removing oversight). `editor/agy_research.py` runs jobs in parallel.
- YouTube through Antigravity (2026-12-01): its yt-dlp downloads went through where the agent's own had been refused
  (10 clips for Ma-Indar in ~4 min), told to use no cookies, tokens or bot-check workarounds. The user: "antigravity can
  do the job and does not get blocked ... leave youtube and any tedious work for it".

## Lightning Studio (the user's extra machine; its network is not blocked like Claude cloud's)
- Studio **claudeArm** (CPU, free tier) in teamspace `training-optimization-project`. The user's own account.
- Agent access from a cloud session: `pip install lightning-sdk`, then `lightning login --no-browser --no-keychain`
  run in the background with its stdin on a fifo; the user approves the printed URL and sends the one-time code, which
  goes into the fifo (same pattern as the Drive sign-in). The login lasts 7 days on that machine.
- Then `lightning_sdk.Studio(name='claudeArm', teamspace=..., org=...)`: `.start()`, `.stop()`, `.run(cmd)`,
  `upload_file` / `download_file`.
- Not usable: an API key saved as a proxy network secret (Lightning wants it exchanged for a token first; sent as a
  header it gets 401). SSH (port 22 is not proxied).
- Lightning can lock its API (History, 2026-12-01): check `~/.lightning/lockdown_flags.json` after any CLI call
  before debugging further.
- Claude Code on the Studio plus `claude remote-control` is another route. It is independent of Lightning's API, but
  the user's sign-in there failed twice (the localhost callback, then the paste prompt).

- **The Studio stops itself after ~10 idle minutes** (the user, 2026-12-02: "use the cli to always check and starting
  it if off"). `editor/studio.py` (the Studio's name: `studio.json → lightning_studio`) checks it with the Lightning SDK and starts it (~3 min); `editor/bridge.run` calls it
  whenever the bridge heartbeat is stale, so commands never wait on a stopped machine. Use the Studio for anything this
  machine cannot reach (GitHub repos outside the session's scope, freepats, NASA, YouTube) and for persistent libraries
  (`~/work/score/libs`).

### Studio bridge (the route in use; built 2026-12-01, the user approved each step)
Commands and files travel through the user's own Google Drive (`Studio/bridge/`: to-studio, from-studio, done,
transfer, status.json, studio_bridge.py; ids in `studio.json → bridge`). No public relay, no open port: only the user's
Google account can write there. The auto-mode safety check refused a public relay (ntfy) and a background command runner
set up without the user; the user then switched the permission mode and approved the build step by step.
- **Studio side** (`bridge/studio_bridge.py`, standard library + gcloud): lives in the persistent studio folder
  (`/teamspace/studios/this_studio`) with its own gcloud install and sign-in (`.gcloud`), polls to-studio every 3 s, runs
  each command with `bash -lc` (default timeout 1 h, output tail 30 kB), writes `res-<id>.json`, a heartbeat every
  minute. Starts itself from `.lightning_studio/on_start.sh` and `~/.bashrc`; a file lock keeps it to one copy.
- **Agent side** (`editor/bridge.py`): `python -m editor.bridge status | run "<cmd>" [--timeout s] | put <local>
  [studio path] | get <studio path> <local>`. Long jobs: start with `nohup … &` and read their log in later commands;
  large outputs: write a file and `get` it.
- **Setup on a Studio** (the user pastes one line in its terminal, then the code Google shows):
  `cd /teamspace/studios/this_studio 2>/dev/null || cd ~; export CLOUDSDK_CONFIG=$PWD/.gcloud; [ -x google-cloud-sdk/bin/gcloud ] || (curl -sSL https://sdk.cloud.google.com | bash -s -- --disable-prompts --install-dir=$PWD >/dev/null 2>&1); google-cloud-sdk/bin/gcloud auth login --enable-gdrive-access --no-launch-browser && curl -sfo studio_bridge.py -H "Authorization: Bearer $(google-cloud-sdk/bin/gcloud auth print-access-token)" "https://www.googleapis.com/drive/v3/files/<studio.json → bridge.script>?alt=media" && python3 studio_bridge.py install`
- After changing `bridge/studio_bridge.py`: `put` the new file, copy it over `studio_bridge.py`, then run
  `python3 "$BRIDGE" restart` through the bridge (detached; it matches the loop by exact argv). Never
  `pkill -f 'studio_bridge.py run'` from a bridge command: the command's own shell matches and dies first.
- **Live on claudeArm since 2026-12-01**: HOME = `/teamspace/studios/this_studio` (persistent, 369 GB disk), 4 cores,
  15 GB RAM, conda Python 3.14 (persistent), node 22, git. Installed for the agent: yt-dlp (pip, persistent), ffmpeg
  (apt; `on_start.sh` reinstalls it if a restart drops it). YouTube and Wikimedia downloads work from there (Wikimedia
  wants a descriptive User-Agent: `TarikDanteStudio/1.0 (documentary research; low volume)`). Lightning's own
  `on_start.sh` template confirms it runs on every Studio start. Work files go under `work/`.
  On a Drive 401 the bridge fetches a fresh token and retries; a Studio stop/start brings it back by itself.
- Lightning's terminal is **zsh**: the bridge's start hook goes into `.zshrc` too (`python3 "$BRIDGE" hooks`). Opening a
  terminal before that fix did not start it; a Studio stop/start always does (on_start.sh), and the agent can do that
  itself: `Studio(name='claudeArm', teamspace='training-optimization-project', org=<user>-org)` (the teamspace belongs
  to the user's organisation) → `.stop()`, `.start()` (~4 min). Status/start/stop work during the API lockdown;
  `.run()` does not.
- **YouTube on the Studio**: the Studio is pinned to Lightning's GCP cloud (`gcp-lightning-public-prod`); some of its
  addresses get "Sign in to confirm you're not a bot" on every player client. A Studio stop/start gives a new address
  (2026-12-01: the second one worked). Subtitles hit 429 quickly: fetch videos and subtitles in separate runs.
- **Antigravity CLI** installed on the Studio (`~/.local/bin/agy`, self-updating). Its sign-in waits only 60 s for the
  code, too short to relay through chat: the user runs `~/.local/bin/agy` in a Studio terminal once.

## Storage: Drive is the store, every machine a working set
The user (2026-12-04): "its storage gets larger, which costs money even when idle. that's why i pay for drive." So the
Studio keeps only what its next job needs; `python -m editor storage` reports (Studio, this machine, `--drive <p>`) and
`--clean` removes what is rebuildable and old (the rules and their reasons are the table in `editor/storage.py`):
- **keep**: slow to make (score libraries, gcloud), and the studies of the user's references until archived to Drive
  (lesson 85). **auto**: rebuildable, removed after its days (Antigravity's job history 3, score renders 14, reference
  videos 30, a parked Blender 30). **ask**: a project's research footage and anything unknown: freed by `close <p>`.
- Cleaning is automatic (the user, 2026-12-04: "the brain should manage it", `studio.json → lightning_studio.auto_clean`):
  `ready` runs `storage.auto()` while the Studio is awake. "Show the storage" is the report; "clean the Studio" does it now.
- Download per step, not per project; 480p proxies where the step allows. Upload results to the project's output folder,
  list it to confirm (lesson 23), then free the local copy. `python -m editor cache --clean <p>` frees a finished step.
- Every round's render goes to Drive by itself (`editor round` → `keep`, `rounds/video/kept.json`); a finished video is
  `python -m editor close <p>` (retro, learning, claim, storage; Drive trash only on the user's yes).

## Rendering
- **Here** (4 CPU cores in a cloud session): voice stage and 480p previews are fast (below). Measure the first real
  picture render before moving it.
- **Previews are drafts: 960×540**, never 1080p (the user, 2026-12-01: "you should not render 1080p for preview").
  1080p only once the direction is liked. Pixel amounts in the finish (grain, weave, parallax) are defined for a
  1920-wide frame and scale with it, so a draft shows the master's look.
- **Footage + finish builds go to a Colab GPU**: `python -m editor.plates <spec> --draft --gpu`. Here: cut and
  cover-fit each clip (ffmpeg), draw the type layer alone (Remotion PNGs with alpha, only frames that carry type are
  sent), mix the sound. There (`colab/render_job.py`): finish every plate and the photo depth moves on the GPU
  (`editor/gpu_finish.py`, a PyTorch port of `finish.py`/`parallax.py`: 66–70 dB PSNR against them, same grain
  strength), lay the type over, final finish, NVENC. Colab is asked from the build's first second and this machine's
  CPU races it (Colab above); one-minute draft, measured 2026-12-03: 2 min 28 s to 2 min 46 s with the type reused.
- **Picture kit** (`python -m editor kit <p>`): Arabic fonts (Alexandria, Noto Kufi/Naskh Arabic, IBM Plex Sans
  Arabic, Aref Ruqaa; SIL OFL) from github.com/google/fonts, Natural Earth borders (public domain; point-of-view edition
  per channel), 10m relief rasters (naciscdn.org, ~1 GB), seeded textures, the assets from Drive (or their public
  `fetch_url`, kept in Drive after: `kit --keep`), depth maps, and our own shots (`made_by`). NASA's eoimages host
  and Wikimedia refuse cloud-session downloads (2026-12-03; lesson 35); a refused download no longer stops the kit.

## History
Records, not instructions: measurements and tests that the rules above came from.

- **Colab, 2026-12-01 to 03**: a T4 did the 15 s finish job in 11.5 s, an L4 (2.33 units/h) in 8.9 s; Drive → Colab:
  171 MB in 3.6 s (48 MB/s); a big package through Drive: 40 MB in 0.8 s (Colab's upload gave HTTP 500 on 81 MB,
  2026-12-02; one `colab exec` stalled once). Asking side by side, 2026-12-03: both refused twice, a T4 on the third
  try (1 min 35 s); in a build, ready on the second. The start check: a long job seen running at 10 s, one that never
  began caught in 19 s. Balance on 2026-12-03: 650.7 units.
- **Lightning API lockdown, 2026-12-01** (`/v1/config` → `apiLockdown: true`): Studio commands refused (403);
  sandboxes, jobs, SSH and file transfer closed; status and start/stop kept working.
- **Bridge, 2026-12-01 evening**: the loop sat on Drive 401s for 20 minutes (gcloud handed out a token close to expiry
  and the bridge cached it for 25 min); a `pkill -f` from a bridge command once took the bridge down (the user had to
  open a terminal).

- **Warm window, tested 2026-12-02** on a plain runtime (T4 and L4 refused for over 3 minutes that day): a warm
  reuse was ready in 2.9 s against 9.7 s new; the reaper stopped the machine at the end of the window; with the
  reaper killed, the machine released itself about 2 min after its last job (usage 0.00/h).
- **Ma-Indar minute r5, 2026-12-02 (81.7 s, 23 plates, 960×540, T4)**: GPU work 49–59 s; total 1 min 50 s – 2 min with the
  type layer reused, 5–6.5 min when the type changed (Remotion drawing 2,043 frames here + WebP: ~4 min, the slow part
  now). The GPU is requested after the type layer so it never waits idle.
- **Ma-Indar test_r4 (15 s), 2026-12-01**: CPU 1080p 3–6 min a build; GPU draft 1 min 43 s total (L4: GPU work 9 s,
  upload 21 MB) and ~50 s of local work (type layer 18–22 s, clip cuts 3–4 s, sound 2.5 s). The machine then waits
  5 minutes for the next build and stops (Colab → warm window; until 2026-12-02 it stopped after every build).
- **Ma-Indar picture v1, 4 cores here**: 81.7 s at 0.5 scale (960×540) in 158–185 s; at 2/3 scale
  (1280×720) in 234 s; a single still in ~15 s (each still re-bundles). Remotion-only cuts stay
  here; anything with a per-frame finish or footage goes to Colab (above).
- **Costs measured** (voice, desk): Voice (4 cores, 10.5 min take): analyze 2 s · align 2.5 min · prepare 10 s · render ~20 s · chain ~15 s · audio round ~20 s. Video desk round for a 72 s clip: 12 s (preview, filmstrip, waveform). `setup.sh` on a warm container: 30 s.
- **Studio bridge, 2026-12-01**: tested on a stand-in here (commands, a 300 kB file both ways, identical; restart via
  on_start.sh). The first restart method (`… stop; sleep 1; … ensure` as one command) could kill the bridge running it.
