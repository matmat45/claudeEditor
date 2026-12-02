# Repo health: keeping the brain trustworthy

The user (2026-12-02) wants to "trust the black box": every iteration better, faster and more efficient, nothing that
misleads an agent or invites a lazy generic shortcut, and the same behaviour whichever agent opens the repo (Claude
Code in the cloud, Antigravity on a persistent machine). The repo is only as good as what a *fresh* agent reads in it.
Instructions that fall behind the work are the main risk: an agent follows them confidently and repeats a mistake the
user already corrected.

## The three guards
1. **`python -m editor selftest`** runs in seconds; the doctor runs its quick version at every session start. It
   checks:
   - paths and commands named in the docs and skills exist;
   - JSON files parse, and backlog items are complete;
   - skills have their headers, and `.agents/skills` really shows them (`--fix` repairs the link, or makes a copy on
     Windows);
   - the `AGENTS.md` current state is not older than a project's checkpoint;
   - a channel bible is not older than that channel's round notes (full run only);
   - no tokens, keys, emails or the signed-in account's email are in tracked files, and no media is in git;
   - every Python file compiles.

   A problem it reports is fixed before the next step.
2. **The learning steps write where agents read.** Each round's notes are recorded in:
   - the project (rounds, README);
   - `docs/lessons.md` (mistakes);
   - `docs/picture-craft.md` / `docs/sound/` (craft);
   - the channel bible (style: one evidence-log line every round);
   - the library (status of what was used);
   - the asset list (sources and licences).

   When a later rule overrides an earlier one, the earlier one is marked *superseded*, never left standing.
3. **A cold-start test after big changes.** A fresh agent with no memory of the work opens the repo and answers: what
   is this, which machine am I on, what is the next step, how do I collect the user's notes, and what is confusing or
   contradictory? Its confusions are fixed in the docs.
   - **Antigravity**: run on the Studio through `editor/agy_research.py`, with the prompt in this file's audit log.
   - **Claude**: run in a new session.

## Skills and tools improve too
A skill step that was skipped, or that misled, becomes one of three things:
- a sharper step in the skill;
- a check in `selftest`;
- a tool that does the step.

Two examples from the first audit: the bible fell behind, so `selftest` now compares dates; and agents without Claude
had no desk, so there is now `desk serve`. Proactive ideas live in `docs/improve.md` (backlog and ledger).

## Deep reviews: how the reasoning level is used
The user (2026-12-02): "you noticed mistakes your opus 5.5 high effort brother didn't notice. but for fast work and
efficiency, I do use high effort when working, same goes in antigravity ... is the approach to just work ... and after
one or few projects, I open fresh new session, switch to max reasoning and ask you to review the repo and improve?"

**Yes. Work at the usual level; deep-review at the highest, on a rhythm.**
- **Day to day**: Claude at high effort; Antigravity with Neon high or the orchestrator. The repo carries the rigour, so
  a normal session does not need to rediscover it: rules with evidence, briefs (rule 8), skills, `selftest` at every
  session start, the improvement loop.
- **The deep review**: a fresh session at the highest reasoning level (Claude max effort; in Antigravity its strongest
  setting, for example Neon xhigh). Run it:
  - after each finished project, or every three weeks or so;
  - after a big new capability;
  - when `python -m editor status` says it is due (21 days or 5 review rounds since the last one);
  - or whenever something feels off.

  Skill `deep-review`.
- **Different eyes catch different things.** The cold-start test uses another model family than the reviewer: Claude
  reviews and Gemini cold-reads in Antigravity, or the other way round.
- **Breadcrumbs.** A normal session that notices something off but outside its task writes one line under "For the
  next deep review" below (or a backlog item), instead of letting it pass.

## For the next deep review
(one line each: date, what was noticed, where)

## Audit log
### 2026-12-02: the first full audit (after Ma-Indar video round 5)
Asked by the user: "is learning loops and skills improvement loops top tier ... if the repo is used in pure antigravity
... nothing that might cause lazy generic shortcuts ... will each iteration be better, faster".

**Found and fixed:**
- **`AGENTS.md`** current state described round 2, not round 5.
- **`docs/workflow.md` and `docs/picture.md`** taught the rejected v1 engine (`editor cut`, counters, desk clippings)
  and stock music. An agent following them would have rebuilt what the user rejected in rounds 1 and 4.
- **The channel bible** had stopped at round 2. The round 3–5 decisions (no PowerPoint, no ministry clips, night maps,
  scores in code) were only in lessons and craft notes.
- **Contradictions:**
  - `docs/picture-craft.md` still said a hard music stop "lands as weight", a Hydrogen claim the user overturned in
    round 4.
  - The bible says "not orchestral" (r12, "too classic"), but the r7 score is strings and piano. It is now an open
    question for round 5, with an alternative ready.
  - `references/README.md` said to avoid YouTube, but the user gave YouTube to Antigravity on 2026-12-01.
- **The library** still listed counters and typed quotes as usable recipes, and the work of rounds 3–5 was missing:
  the night map, the institutional remaster, the score in code, the sound buses.
- **The project's asset list** stopped at round 1: 14 sources used in the minute had no recorded source or licence.
  They are now recorded, with a pre-publish checklist (news excerpts are fair-use candidates, not licences).
- **Portability:**
  - The Review Desks only worked inside Claude. There is now `python -m editor desk serve`, tested in Chromium.
  - The score's sample libraries had no install command. There is now `python -m score.libs`.
  - On Windows, the `.agents/skills` link breaks silently. The doctor reports it and `selftest --fix` repairs it.
  - The doctor now prints which machine and agent it runs on.
- **Small errors:** one wrong path in `docs/learning-loop.md`; a stale docstring in `score/sampler.py`; a backlog claim
  of mine ("no round robins") that was wrong.

**Cold-start test, the same day** (Antigravity on the Studio, read-only: Gemini 4 Carbon and Gemini 4 Neon, 2–8 min
each). Both models, with no memory of the work:
- saw all 8 skills through `.agents/skills`;
- named the machine (`lightning-studio`) and what that changes (no bridge; local desk with port forwarding; local
  score renders);
- found the next step (round 5 notes, skill `video-review-round`);
- described the local desk workflow correctly.

They listed about 20 more problems that `selftest` could not see. All are fixed:
- **Skills and code:**
  - a skill named `review-round` in a folder `voice-review-round` (`selftest` now checks names);
  - OpenCV and pedalboard missing from `requirements.txt` and the doctor;
  - the r7 cue defaulting to the upright piano, not the Salamander grand it was delivered with;
  - the doctor reaching for the Studio bridge on machines that have none;
  - `desk notes` not saving ratings and blind picks;
  - the desk binding to localhost on the Studio;
  - no path for a round already published on claude.ai.
- **Stale or contradictory text:**
  - `editor shot` documented with the wrong arguments;
  - two GPU passages contradicting the warm window;
  - two ways to update the Studio bridge, one of them dangerous;
  - "music once the picture holds" against the user's "music from the first draft";
  - "silence is a tool" against "no dead air" (now: silence of the music, never of everything);
  - old re-pacer-era passages in the profile and the export skill;
  - the intake skill asking the user where outputs go, and a prose `transcript` field that would crash
    `pacer transcript`;
  - the project README saying "Picture: not started".

Also found: Drive's per-minute quota is shared through gcloud's OAuth client. `pacer/drive.py` now backs off and
retries, the bridge polls less often, and a client of the user's own is an `ask-user` item in the backlog. The bridge
cuts command output at about 30 KB: long answers go to a file, then `bridge.get`.

**Added:**
- practice drills (`practice/`, skill `practice`);
- rule 8 in `AGENTS.md` (brief before building, check before showing: the guard against generic shortcuts);
- this file and `selftest`.

**Cold-start prompt** (for Antigravity on the Studio, or any fresh agent; read-only):
> You are opening this repository for the first time. Follow its own instructions (AGENTS.md, the skills in
> .agents/skills). Without changing anything, answer:
> 1. What is this repo for, in two sentences?
> 2. Which machine are you on, and what does that change for you?
> 3. What is the current project's next step, and which skill would you use?
> 4. How would you show the user a new cut and collect their notes, given the tools you have?
> 5. Which skills can you see?
> 6. List anything confusing, contradictory or out of date that you noticed, with the file and line.
