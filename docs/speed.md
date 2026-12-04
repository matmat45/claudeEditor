# Speed: the fastest route, for every job

This guide binds every agent that runs the brain (Claude, Antigravity, any other) and every kind of work: projects,
practice drills, studies of references, library tools, research, voice and sound. The user (2026-12-04): "always
figure out the fastest render and build route, ... watch out for how videos are made and not write inefficient code
that causes painful slowdowns ... I don't want to wait an hour or so for few preview minuets, that's insane." Every
project draws different things, so the rules are about how any picture is made, not about one engine (lessons 67, 69-72).

**Speed never comes out of the look** (lesson 83). The fast route is engineering: the right machine, profiling, caches,
only what changed. It is never a cheaper move, a skipped motion blur or a fade where the direction asks for a camera
move: a move the video's direction needs gets its render time, and `--over-budget "why"` exists for exactly that.

## The budget
- **A draft render: at most 2 min + 1.5 x its picture's duration** (three preview minutes: under 6.5 min).
  `python -m editor.engine` projects the time before it starts and refuses a render over budget unless it gets a
  written reason (`--over-budget "why"`), which goes to the ledger with the run.
- **A round** (render, build, join, desk): its time is in the ledger (`python -m editor improve ledger`). A whole-video
  round near an hour is a lesson and a fix, not a fact of life.
- **Times told to the user** come from the ledger or the session log, never from memory (lesson 69).

## Writing code that makes frames
1. **Use the one machinery.** A frame engine (a world, an animation, a drill's imitation, a made shot) is a module
   for `editor/engine.py`: the project writes `frame(T, W)` and a few hooks, and gets profiling, the budget, the fastest
   route, the farm and the chunk cache. A render loop of one's own (a pool and an ffmpeg pipe) is refused by `selftest`
   (older shot modules are listed there until they move).
2. **Draw the still once; per frame only what moves.** The waste found so far, each with its fix:

| waste | where found | fix |
|---|---|---|
| ~8,600 country outlines turned into arrays and projected one by one, four times a frame, visible or not | Ma-Indar map, round 17 | converted once, projected in one call, what is off view skipped: 0.68 → 0.19 s a frame, the same pixels |
| the same map drawn again while the camera holds | the map | reused while the camera does not move (46 % of round 17's frames) |
| a 700 MB raster decoded by every process | the map | kept as `.npy`, memory-mapped: 2.7 s → 0 s a process |
| the whole film rebuilt to change its finish | builds, round 17 | the picture before the finish is kept; a new finish runs alone (`plates` → `finish_only`): a scene in 40 s, no machine |
| static labels drawn by a browser every frame, on half the cores | the type layer | each text drawn once at rest, only moving frames by Remotion, every core (`editor/typelayer.py`): ~4 min → 26 s a minute |

   The patterns behind them, to check in any new engine: work that does not depend on time done every frame (load,
   parse, lay out, decode once, cached by content); Python loops over thousands of items a frame (vectorise: one numpy
   call); float64 where float32 or uint8 do; blurs and resampling at full size where a smaller size is enough; video
   decoded frame by frame through a subprocess (extract once); identical frames computed again (holds, still
   backgrounds: memoise by state); everything every frame shares loaded after the workers fork (load it before).
3. **Profile before any long run:** `python -m editor.engine ENGINE profile`. It prints ms a frame, where the time goes,
   and suspects: a function of ours called 1,000 times a frame, or one call taking 30 % of it. A suspect is fixed
   before the render, and the fix is checked to give the same picture (largest pixel difference 0, or an explained one).

## Routes
- **Frames:** `render` picks the route by its projection: this machine when it takes under 2 minutes, otherwise the
  farm (Colab CPU high-RAM machines and this one, in 10 s chunks; `editor/farm.py`). Never this machine's cores by
  habit; a machine with many cores counts them (the projection uses `os.cpu_count()`).
- **On the farm:**
  - A machine gets only what the engine names in `common()` and `needs()`, so they must name every file a frame
    reads, derived ones too (a moving photo's depth map was missed once).
  - A chunk that fails on a farm machine is redone here and named in the run's summary.
  - A chunk a machine holds too long is taken over here, and the first result counts. The run never waits on a hung
    machine.
- **GPU work** (finishes, depth, models, stills in motion): a Colab GPU raced by this machine's CPU (`plates --gpu`,
  `still_motion`).
- **Machines come only through `colab_gpu.Ask`.** It asks again and again, because a refusal is temporary. `selftest`
  fails any other code that asks for a machine (lesson 71).
- **What was measured (2026-12-04):**
  - Colab CPU high-RAM machines: 8 cores each, three in 9-11 s.
  - T4s: after 1 to 8 tries.
  - Uploads from a cloud session: about 2.5 MB/s, so ship only what a chunk reads, and let a machine fetch public data
    itself. Drive to Colab runs at 48 MB/s.
  - H100: not on this account.

## Never redo what did not change
- **Engine chunks render again only when their inputs or the code changed** (the engine's `inputs()` hook). Notes on
  three moments mean three chunks, not a film.
- **Before a long render, a sweep:** `python -m editor.engine ENGINE sweep SCENE`, one sheet of frames in seconds. It
  catches what would otherwise cost a re-render (lesson 67).
- **Only what changed, for builds too:**
  - Sound only: `plates --reuse-picture`.
  - Finish only: the kept picture before the finish, with the new finish run here.
  - Drafts at 960×540; 1080p once a direction is approved.

## Each kind of work
- **Projects:** all of the above. The ledger's `picture.engine` and `picture.build` rows show each round's time.
- **Practice drills:** an imitation is an engine like any other (`editor/engine.py`), compared at 320 px
  (`practice study|compare`). A drill's render obeys the budget too.
- **Footage research:** each research job ends by making its clips ready where they landed (proxy, contact sheet,
  facts: `editor/research_media.py`); the editor fetches the sheets first and only the proxies it picks.
- **Studies of references:** measure at the smallest size that answers the question (frames at 320 px, sound at
  16 kHz), cut by cut rather than frame by frame, and contact sheets before full transfers.
- **Library tools and borrowed tools:** a card records the tool's measured speed on our job and where it runs. A tool
  that cannot meet the budget for its job is not proven.
- **Research and bulk labour:** in parallel on the Studio (`agy -p`, capped at cores − 1). Proxies and sheets come
  first; originals only for the clips that are picked.
- **Voice and sound:** renders are deterministic, so they are cached by their decisions. Scores render on the Studio
  (`score/`).

## The loop that keeps it fast
- **Every job logs its time** (`improve/ledger.jsonl`); `python -m editor improve scoreboard` shows per job whether it is
  getting faster (builds: 4.7 → 1.7 times real time over 75 builds, 2026-12-04) and flags a run 1.5x slower than its
  kind's median; `status` shows the headline and `checkpoint` the regressions.
- **Speed ideas live in `python -m editor improve`.** Ideas with impact 3 are due, and the checkpoint lists them at every
  merge. A due idea is built before the next round on its path, never left filed (lesson 70).
- **A slow step found by the user, the ledger or a profile** becomes a lesson, a fix and a check (`docs/health.md` → the
  ratchet).
