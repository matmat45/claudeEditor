---
name: practice
description: Learn a technique by imitating it until our version matches, then file it as a reusable tool with a technique card - when the user says "practice", "learn this", "can you do this?", "replicate it", "reverse engineer this", "how do they do this transition / effect / animation / sound / track", "here's a tutorial", drops a technique in the inbox to learn, or wants something they saw adapted to a moment of the current video. Also for "practice mode" in a session with no project work.
---

# Practice drill

Method, rights and folder layout: `practice/README.md`. One drill at a time; drills never change a project's
timeline on their own. No reference yet? Build the best version from your own craft (`docs/direction.md`): it refines, never gates. Many waiting in `practice/queue.json`: the order is what the active project's next step needs, then
the user's own emphasis, then the cheapest (`python -m editor inbox` proposes it); more than three, ask the user once.

1. **Open the drill**:
   `python -m editor practice new <slug> --kind <transition|effect|animation|type|camera|pacing|music|sound|other> --title "…" --source <link or file> --words "<the user's words, verbatim>"`
   - For a moment in the current video, add `--for <project> --at <time>`.
   - Fill `brief.md` (`AGENTS.md` rule 8) and run `python -m editor improve --for <kind>`.
   A **tutorial** (someone explaining how they do it): first get its words (captions, or a transcript on Colab) and
   the frames where settings are on screen. Write the method as steps with values and map each tool to ours
   (`practice/README.md` → tutorials), then continue below.
2. **Get the exact segment** at its native frame rate:
   - YouTube through Antigravity (`agy` on the Studio, or directly when you are Antigravity);
   - social platforms through the inbox.

   Keep the segment in `practice/.cache/<slug>/` and in Drive `Studio/practice/<id>/`, with source and licence in
   `brief.md`.
3. **Study it**:
   - Run `python -m editor practice study <slug> --video <file> --from <s> --to <s>`.
   - Open `sheet.jpg`, `curves.png` and the frames around each event.
   - Write `study.md` in numbers: phases in frames, easing, layers, blur, light, colour, sound against picture, and
     how it was probably made.
   - Set its status in `practice/queue.json` (studying → building → review → done or parked).
4. **Build it as a tool with knobs**, in the engine where it belongs (`practice/README.md` step 3), on our own
   material (`practice/kit/`). Frames drawn in code go through `python -m editor.engine` (profile, sweep, render on
   the fastest route: `docs/speed.md`); a drill waits no longer than a project does.
5. **Compare and iterate**:
   - Run `python -m editor practice compare <slug> --ref <file> --ours <render> [--ref-from s --ours-from s --dur s]`.
   - Log each attempt in `attempts.md` (what changed, the numbers).
   - Up to about five attempts on your own; then show the best one and say what is still off. Once it matches, make one
     version that goes past the reference (ease, blur, sound, fit) and show both: "replicate and improve".
6. **The user judges** on the practice desk.
   - Build a round with project `practice`:
     - tracks: reference | ours side by side (`compare_K.mp4`), ours on a project-like shot;
     - optionally a blind pick: which one is the original?
   - Publish it with skill `video-review-round` (Claude), or `python -m editor desk serve practice` (other agents).
   - Ask for nailed / close / off, and notes.
7. **Generalise**: two or three variations (other material, direction, duration). Name each knob's safe range.
8. **File it**:
   - `card.md` (the technique card: function, energy and family, when / avoid / how often, knobs, cost, adapt,
     pairs with / clashes with, evidence);
   - a `library/catalog.json` entry (kind `technique`, status `trial`, the same card fields);
   - the video's `direction.md` when a project uses it;
   - `references/` if the source creator matters.

   Then the ledger line (`from editor.improve import log`), the retro (`docs/improve.md`), commit, and a pull request
   merged into main.
9. **In a project** (`for`): adapt the technique to the project's look grammar (`practice/README.md` → one hand) and
   show it in the project's next desk round, named in the round message.

Rights, always: a replica of someone's footage, art or music stays private study. What we keep is the technique,
re-expressed on our material. Never reuse a melody or a recognisable part.
