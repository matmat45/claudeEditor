# Practice: learning a technique by imitating it

The user (2026-12-02): "studying by imitating to make sure you can replicate and setup the backbone you add in library,
references, examples ... also useful when actively working on a project and I liked something to get inspired from and
adapt to the project ... the practice mode idea. Where I like something specific and ask you to learn from it and
replicate it to broaden the examples, library, references, creative backbone ... a transition, a specific track, a
pacing task, a specific effect, an animation style, some crazy stuff to reverse engineer. So when succeeded, can be
added to our bible folders, each stuff we add you can reason when and how to add it in any project ... and adapt it to
overall project so it won't look like Frankenstein."

**Why imitation.** Studying a reference tells us *what* someone did. Rebuilding it until ours matches teaches us *how*:
- the exact timing in frames;
- the easing curve;
- what sits on which layer;
- the blur, the light, the sound hit two frames early.

That is how painters copy masters and musicians transcribe solos. What remains afterwards is a tool with knobs and a
card that says when to use it. A reference (`references/`) is studied and measured: pacing, a channel's overall taste. A
**drill** is for a specific technique we must be able to *do*.

## Two ways in
- **Practice mode**: no project needed; it builds the backbone. The user says "practice: <this>" or "learn this",
  drops a file or link in the inbox, or just names something. Drills wait in `queue.json`, and `python -m editor status`
  shows them.
- **In a project**: the user likes something and wants it adapted to a moment of the video. The drill records the
  project and the moment (`for`). Its last step is the adaptation on the project's desk, not a separate round.
- **From the scout or the inbox, unasked**: a moment the user marked is a drill candidate by default (`docs/inbox.md`):
  the client showing it is the request. A **whole look** (aesthetics, pacing, choreography, sound) is a look study:
  its signature techniques become drills, and the look is kept in `looks/` (`looks/README.md`).

A drill never changes a project's timeline on its own, and it is committed separately. One drill at a time, unless the
user asks for more.

## Tutorials
A tutorial teaches by explaining (a YouTube walkthrough of an effect, a sound-design breakdown, a pacing lesson). Paste
the link, in chat or in the inbox scout with the intent *Tutorial*, and the drill starts from the explanation:
1. Get the video and its words: captions through Antigravity (`yt-dlp --write-subs --write-auto-subs`), or a
   transcript made on Colab when there are none. Grab the frames where settings or panels are on screen.
2. Write the method in `study.md` as steps with values: tool, setting, number, order. Name the tutorial's tools (After
   Effects, Blender, DaVinci, a plugin) and the equivalent in our engines for each step.
3. Then the normal loop below: build it, compare it with the tutorial's own result, show it, file the card. A
   tutorial's paid presets or assets are never copied: the method is what we keep.

## The drill loop
Before step 1, write the brief (`AGENTS.md` rule 8): what the user likes, in their words; what we must reproduce;
what done means. Use `python -m editor practice new <slug> --kind … --title … --source … --words "…"`.
1. **Get the exact material.** Fetch the segment at its native frame rate and best quality (YouTube through
   Antigravity; social platforms through the inbox). Cut it with one second of context on each side.
2. **Study it.** `python -m editor practice study <slug> --video <file> [--from s --to s]` writes:
   - every frame, and a numbered contact sheet;
   - curves on one time axis: motion (optical flow), zoom and rotation, brightness and colour, cut points, sound
     level and onsets;
   - `study.json`, the numbers.

   Then look at the frames yourself and write `study.md` with numbers, not adjectives:
   - how long each phase lasts, in frames;
   - the easing (how long from 10 % to 90 % of the move, and whether it is asymmetric);
   - layers and their order;
   - blur, streaks, light and colour shifts;
   - where the sound sits against the picture (a hit 2 frames before the cut?);
   - for type: font class, tracking, how letters enter;
   - for music: tempo, key, form, instrumentation, how dense it is under a voice, reverb and width.

   End with how it was probably made and which of our tools can make it. What the rebuild taught (what worked, what
   failed, the trick that made it match) goes on the card's `adapt` and in `attempts.md`: it is the experience the next
   similar job starts from.
3. **Build it as a tool, not a copy**: code with knobs in the engine where it belongs, so what one drill learns serves
   every later video (the user: "the experience from writing code to replicate something ... applied when the creative
   decision calls for it"):
   - a move, a transition, a camera behaviour, an ease or a light: `editor/moves.py`, the shared motion vocabulary every
     engine uses (a new function with knobs, or new knobs on one; its self-check grows with it);
   - a GPU effect in `editor/gpu_finish.py`;
   - a type animation in `motion/src/`;
   - a sound move or arrangement idea in `score/`;
   - a pacing rule in `docs/voice/pacing.md`;
   - an animation or a world drawn frame by frame: an engine for `editor/engine.py` (profiled, a time budget, the
     fastest route; `docs/speed.md`), never a render loop of its own.

   Render it on our own material from `practice/kit/` (our footage, photos and text, so every drill is comparable),
   and on a still from the reference only for the private side-by-side.
4. **Compare, and iterate yourself first.** `python -m editor practice compare <slug> --ref <file> --ours <file>`
   writes:
   - a side-by-side with frame counters;
   - the two sets of curves overlaid;
   - the numbers: motion correlation, peak timing offsets in frames, brightness and sound correlation.

   Fix what the numbers and your eyes show. Up to about five attempts before the user sees it; after that, show the
   best one and say plainly what is still off.
   **Then improve it**: once ours matches, make one version that goes past the reference (a cleaner ease, motion blur
   where theirs judders, a richer sound, a better fit to our material) and show both. The user asks to "replicate and
   improve"; a copy is the floor, not the goal.
5. **The user judges** on the practice desk (`python -m editor round practice …`, or `desk serve practice` without
   Claude):
   - reference | ours, side by side;
   - ours on a project-like shot;
   - optionally a blind pick ("which one is the original?").

   Ratings: nailed / close / off, plus notes.
6. **Generalise.** Make two or three variations on different material, direction or duration, to prove the tool
   adapts rather than stamps. Name the safe range of each knob.
7. **File it.**
   - `card.md`, the technique card (below).
   - A `library/catalog.json` entry: kind `technique`, status `trial`. It becomes `proven` once a real video uses it
     and the user approves that round.
   - A line in the video's `direction.md` when a project uses it (a look is per video).
   - The reference in `references/` if the source creator matters.
   - The ledger (`improve/ledger.jsonl`: how long the drill took) and the retro (`docs/improve.md`).

## The technique card (`practice/<id>/card.md`, mirrored in the library entry)
- **What it does for the viewer** (its function): a reveal, a jump in time or place, scale, emphasis, a release of
  tension, a breath.
- **Energy and family**: calm or aggressive; organic/film, graphic/flat, digital/glitch or tactile/paper.
- **When to use it, and when not**: for example not under dense information, at most once a minute, never twice in a
  row.
- **Knobs** with safe ranges and defaults, and its **cost** (render time, GPU).
- **How to adapt it**: what it takes from the project's look grammar (below), what stays fixed.
- **Pairs with** (a sound hit, a pacing beat) and **clashes with** (techniques of another family).
- **Evidence**: the drill, the user's verdict, the videos that used it.

## One hand: no Frankenstein
A video must feel made by one editor, so every technique bends to the video, never the other way round.
- **Look grammar first.** At the start of a project the picture brief fixes:
  - one visual family;
  - an easing family (for example slow-in/fast-out with long tails);
  - a speed range for moves;
  - the palette, grain and halation, and the type.
- **A small palette of moves.** The brief chooses 3–6 techniques for the whole video, *by function*, from the
  library. The same function gets the same technique each time (consistency reads as intent). A new technique joins
  the palette only with a reason.
- **Re-tuned, never pasted.** A technique's drill defaults are a starting point. In a project, its easing, duration,
  colour, grain and sound take the project's grammar.
- **Checked.** Before the desk, list the techniques used, check each is in the palette and within its "how often", and
  check the grammar holds across them. Anything outside it needs a reason in the brief.

## Rights
Drills are private study: copying a master is how one learns, but publishing the copy is not ours to do.
- A replica made from someone's footage, artwork or music never leaves the practice folder or goes into a video.
- What goes into the library is the *technique*, re-expressed on our own or properly licensed material.
- Music: learn the production and arrangement (voicing, density, sound design, mix moves). Never reuse a melody, a
  hook or a recognisable part.
- Every asset in a drill still carries source and licence, like anything else.

## Where things live
```
practice/
  README.md            this method
  queue.json           the drills: id, title, kind, status (queued / studying / building / review / done / parked), for, words
  project.json         the practice desk (desks.video.url) and status, so `round`, `desk serve` and `marks` work here
  kit/README.md        our own test material for drills (what it is, where it lives in Drive)
  <id>/brief.md        the user's words, the source, what to reproduce, what done means
  <id>/study.md        the breakdown in numbers, and how it was probably made
  <id>/attempts.md     attempt log: what changed, the numbers against the reference, the user's verdict
  <id>/card.md         the technique card, once it passes
```
Media (the reference segment, renders, frames) lives in `practice/.cache/` and in the user's Drive
(`Studio/practice/<id>/`), never in git. The code of a technique lives where the engine is, as listed in step 3.
