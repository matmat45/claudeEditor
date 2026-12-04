# The inbox (Drive `Studio/inbox/`)

The user's single drop point for anything they like or want used. The agent sorts, analyses, files and learns; the user
never organises. Agreed with the user on 2026-12-01 ("I am just trying to understand my role ... so don't get confused").

## What the user does
- Drop anything: videos, pictures, sounds, music, code, screen recordings, transcripts, links in a text file, new takes.
- A new video: the voice take (WAV after RVC), the direction script given to Gemini and Gemini's word-timed
  transcript, loose or in one folder, then **new project: …** in chat (GUIDE §5; skill `voiceover-intake`).
- A note is welcome but optional, and vague is fine. Ways to add one, any of them:
  - a text file with the same name: `clip.mp4` + `clip.txt` (or `.md`);
  - a folder for things made of several files: `nice-intro/` with the files and a `note.txt`;
  - nothing in Drive, one line in chat instead ("dropped the clip, love the map move at 0:40").
- What helps in a note (any part is enough): what you like about it; timestamps; which channel it is for (default: the
  channel we are working on); **where it came from**, if it is meant to be used in a video (needed to check the licence).
- No need to say whether it is a reference, an example or a library asset: the agent decides and says so. One word
  in the note helps and settles it: **reference** (taste: style, pacing, sound), **practice** (learn to do this),
  **whole look** (learn this video's entire look), **tutorial** (learn from what they explain), **use** (material for a
  video), plus a project or channel if it is for one.
- **What you show is what you want learned** (the user, 2026-12-04: "I am the client says, look, this looks awesome,
  maybe it can be useful in a project"). You never have to say "practice": every moment you mark is studied, rebuilt
  until ours matches, pushed one step further, and kept as a technique the editor reaches for when a video needs it.
- **The inbox scout** (on the Studio; your private link is in Drive: `Studio/Inbox scout link`). It is the quick way
  for long videos, links (YouTube and Shorts work; Facebook reels, Instagram and TikTok are tried, and when a site refuses it
  asks for the file), pictures and sounds. Mark moments and
  sections, draw on frames, rate shots, pick what it is for, and press Send to inbox. Only the parts you marked
  travel, as a folder `<date>_<title>/` with `note.json`.

## What the agent does
1. **When**: at the start of every session (the `session-start` skill lists the inbox) and whenever the user says "check
   the inbox". Nothing watches the inbox between sessions: no agent runs then, and Drive sign-ins end with the machine.
2. **Scout packages first**: a folder with `note.json` came from the inbox scout. Read `note.json` (or `note.md`)
   first: it has the intent, the project, each note with times, tags and words, the clips (1 s handles, with motion
   and sound curves) and the drawn frames. Do not re-watch the whole source. Act on the intent:
   - practice or tutorial → a drill;
   - whole look → a look study (`looks/README.md` → a look from someone else's video);
   - reference or sharing → `add-reference`, and every moment the user marked is a drill candidate: name the technique in
     each (a transition, an animation style, a pacing pattern, a sound move, a choreography) and queue the ones worth
     learning, saying which in one line (the client showed what they love; that is the request);
   - use → an asset with its licence.
3. **Classify** each item, with the channel it serves (default: the active channel; ask only if it really matters):
   - **reference**: a whole video, sequence or track the user admires → measured, `references/<kind>/` + the Drive copy in
     `Studio/references/` (skill `add-reference`);
   - **example**: one specific move or technique to adapt (a transition, a title animation, a code snippet) → a library
     entry `kind: "example"`, status `trial`;
   - **practice**: a technique the user shows or wants us to be *able to do* ("learn this", "can you do this?", "replicate
     it", "reverse engineer this", or a moment marked in the scout) → a drill in `practice/` (skill `practice`): studied
     by imitation until our version matches, improved one step, then a technique card with code and a library entry.
     When unsure between example and practice, it is a drill: the client showing it is the ask;
   - **asset**: raw material to use in videos (footage, texture, sound, font, LUT) → `Studio/library/<type>/` + a catalog
     entry with source and licence; without a usable licence it is filed as a reference only, and the user is told.
   - **a skill, plugin or tool** (a link to its code, or a note like "learn from this skill") → skill `borrow`:
     fetched and read before any use; the inbox copy is cleared once it is filed;
   - **project input** (a take, its script and transcript) → the video's `input/`, with
     `python -m editor.studio_layout project <slug> --channel <c> <items>`: it makes a new video's folders in the
     same step and moves the items (skill `voiceover-intake`).
4. **Learn**: provisional rules in the channel bible, library entries, measured values (`docs/learning-loop.md`).
5. **Clear the inbox**: every item is moved (never deleted) to its home; the note travels with it. A move costs no
   Drive space and keeps the item's id. Nothing stays behind: when an item's purpose is unclear even after the note,
   ask the user in one line rather than leave it.
6. **Report** in a few lines: what each item became, where it lives, what was learned, any licence problem.
7. **"start the scout"** (the user's phrase): open the scout's link. In a Claude cloud session:
   `python -m editor.bridge run "bash ~/work/scout/link.sh"` (a sleeping Studio wakes first, about 3 min). On the
   Studio: `bash ~/work/scout/link.sh`. On the user's own computer: `python -m editor.scout serve --host 127.0.0.1
   --no-key` and give them http://localhost:8770. The Studio writes the private link into Drive itself
   (`Studio/Inbox scout link`): tell the user it is there; the key never goes through chat (`docs/environment.md`).

## Many items at once, and who chooses the order (the user, 2026-12-04)
`python -m editor inbox` lists what waits, classifies each (by the scout's intent, a one-word note, or what it is) and
proposes the order. The same for every agent:
- **Everything is filed and given a first look in one pass** (moved to its home with its note, measured at the smallest
  size that answers the question, a card with the user's words). It is cheap, so nothing waits in the inbox for its turn.
- **The expensive part is queued**: practice drills and tutorials (hours each) go to `practice/queue.json`, one at a time,
  in this order: what blocks a project (a new take), what the active project's next step needs, the user's own emphasis
  ("first", "important"), then the cheapest. More than three: the user is asked once which first, or "your order".
- **References teach as a set**: one is a data point; a channel's references are measured together, and what they agree
  on becomes a provisional rule (`docs/learning-loop.md`). An item with no note is asked about in one line, never guessed.
- After the scout's **Send to inbox** nothing happens until a chat opens: it checks the inbox by itself at its start, or the
  user says "check the inbox". Nothing runs between chats (no agent is awake then).

## Channels
Every filed item records the channel(s) it serves (`channel(s)` in references, `channels` in the catalog). Items can be
shared when they fit another channel (`channels/README.md` → inheritance).
