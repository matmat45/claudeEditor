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
   - skills follow the open Agent Skills spec, so every agent loads them, and `.agents/skills` really shows them
     (`--fix` repairs the link, or makes a copy on Windows);
   - every borrowed skill or tool carries its source, pinned commit, licence and catalog entry, and our changes to it
     say so in the file (`library/README.md` → borrowed skills and tools);
   - the `AGENTS.md` current state is not older than a project's checkpoint;
   - a channel bible is not older than that channel's round notes (full run only);
   - no tokens, keys, emails or the signed-in account's email are in tracked files, and no media is in git;
   - every Python file compiles;
   - the shape: no orphan folder, doc or module; reading budgets, and `AGENTS.md` under the 24,000 bytes Antigravity
     reads of a rule file; no duplicated passage; the user's guide covers every skill, phrase and question the user
     asked about the brain (below: growing without spaghetti).

   A problem it reports is fixed before the next step. `python -m editor checkpoint` runs the full version before
   every merge, with the closeout questions, and GitHub runs it again on every pull request and every push to `main`,
   whichever agent made the change (`.github/workflows/health.yml`, the check named `brain health`).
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

## The ratchet: how slips are caught, and why they do not pile up
The user (2026-12-02), after noticing the Drive READ ME had not been updated when `bridge/` was added: "what if this
behavior is present through all the repo ... does it catch it anyways in next runs or the slips are consolidated ...
as it improves, will grow stronger ... but also more complex, and that complexity is what I am afraid that might
break".

The defence has five layers. Each one catches what the one before it misses:
1. **One source of truth, generated copies.** When the same fact must appear in two places, one is generated from the
   other:
   - the Drive READ ME from `editor/studio_layout.py`;
   - the setup checklist from the doctor's own checks;
   - each deployed tool's version stamp from its files.

   There is nothing to forget to copy.
2. **Coupled-change rules.** Where generation is not practical, the pair is named: skills ↔ the skills table; tools ↔
   setup, doctor and selftest (the setup contract); user-visible changes ↔ `GUIDE.md`; the Studio layout ↔ the Drive
   layout section; each promise the READ ME makes ↔ what keeps it (`kept_by` in `editor/studio_layout.py`, lesson 52).
3. **Checks at every session start.**
   - `selftest` (offline): paths, commands, JSON, skills, staleness, privacy, code (one way to ask Colab for a machine,
     lesson 71; no render loop outside `editor/engine.py`, lesson 72), library paths, and coupled pairs.
   - The doctor (online): the Studio folder against its READ ME, deployed tools against the repo, sign-ins.

   A slip that gets past one session is reported at the start of the next.
4. **Deep reviews with other eyes.** Semantic drift that no mechanical check sees: a rule contradicted elsewhere, a doc
   describing an old way. Found by a cold read from another model family and a reviewer at the highest reasoning
   level.
5. **The ratchet.** Every slip found, by the user, an agent or a check, is fixed *and* turned into a new check or a
   sharper rule, logged in the audit log or the lessons. So slips do not consolidate: each class can happen at most
   once. The READ ME slip became `studio_layout.py`, a doctor check and a selftest check. The new check at once found
   four more gaps of the same kind in `docs/environment.md`.

When the user says **something feels off about …**, it is a slip report: look at it, say in plain words what happened,
fix the cause, then apply layer 5.

## Growing without spaghetti: the shape rules
The user (2026-12-02): "as brain gets complex and grows with additional setups and tools, pipelines, examples,
workflows ...etc and etc. we dont want to end up with a spaghetti that can confuse us."

Spaghetti is not size. It is five things, and each has a rule with a check, so the brain keeps its shape without
relying on anyone's memory:
1. **One home for each kind of thing.** Every input has its place (`docs/learning-loop.md` → inputs and where they
   land), and every folder, doc and module is on the `AGENTS.md` map or used by something. A new home is rare, and it
   goes on the map in the same change.
   - Prevents: parts nobody can find; the same kind of thing kept in three places.
   - Checked by: `selftest` (orphan folders, docs, modules and Remotion files).
2. **One current way for each job.** When something replaces an older way, the old one retires in the same change:
   its code is deleted (git keeps it, and a line under the doc's History says where), its library entry is marked
   `retired` with the reason, and it leaves the map. A tool set aside for later stays findable: on the map, or in the
   library as `trial` with `parked` and the reason (the 3D terrain tools).
   - Prevents: an agent picking the rejected way because it is still there. The v1 picture engine stood beside the
     plates pipeline until 2026-12-02.
   - Checked by: `selftest` (orphans); closeout question 3.
3. **A reading budget.** What an agent must read has a ceiling: the part of a doc above its `## History` heading.
   Records (rounds, the user's verbatim words, audit logs, rejected directions) go under History: kept, never
   required. Ceilings only go down. A deep review lowers one when it distils; raising one is a deep review's
   decision, with the reason in the audit log, never a way to make a check pass.
   - Prevents: rules drowned in history, so agents skim and miss them. The user profile was 293 lines to read; it is
     now 70, with nothing deleted.
   - Checked by: `selftest` (budgets in `editor/selftest.py → BUDGET`).
4. **Each fact said once.** Elsewhere, a pointer or a generated copy (rule 9). Two exceptions on purpose: the user's
   words are quoted wherever they are evidence, and the guide retells in plain words.
   - Prevents: copies that drift apart. The READ ME slip; the default bible keeping copies of the first channel's
     notes.
   - Checked by: `selftest` (duplicated passages; coupled pairs).
5. **Nothing lives only in a conversation.** The next agent reads only the repo.
   - What the user says goes to the profile.
   - A question about how the brain works is answered in `GUIDE.md`, and recorded as "asked" with its section.
   - An explanation or a promise binds the next agent only once it is written where agents read.
   - Prevents: lost answers (lesson 48).
   - Checked by: `selftest` (every "asked" points to an existing guide section); closeout question 1.

**The gate.** Every change passes `python -m editor checkpoint` before it is merged:
- the full `selftest`;
- for each changed file, the docs that describe it and were not touched (update each, or confirm it is still true);
- five closeout questions;
- the shape numbers.

Then GitHub's `brain health` check (the same full `selftest`) must be green on the pull request before the merge:
`gh api repos/matmat45/claudeEditor/commits/<sha>/check-runs` (or `gh pr checks` where `gh` has full access). After a
direct push to `main`, look at the run on `main`. A red check is reproduced by running `python -m editor selftest` on
that commit: the output is the same. GitHub emails the user "Run failed" when it fails; they agreed (2026-12-02,
`docs/user-profile.md` → GitHub checks), so fix it and do not mention each email.

**Repository settings.** A Claude cloud session reaches GitHub through a proxy that refuses repository settings writes:
deleting or renaming a repo, its visibility (HTTP 403, "Repository settings writes are not permitted through this
proxy", 2026-12-03). Pull requests and merges work. When the user wants a settings change, say so and give them the
clicks on github.com (the repo's **Settings**).

This is where "changed A, forgot B" is caught for code, pipelines and creative rules, not only for a READ ME.

**What stays human.** A check proves that a pointer exists, not that the text it points to is right: that the guide's
answer is still true, that two rules do not contradict in meaning, that a doc does not describe an old way in new
words. That is the deep review's reading, at the highest reasoning level and with other eyes. Whatever it finds
becomes a check (the ratchet).

**The trend.** `python -m editor selftest --shape` gives the numbers: lines to read at session start, docs, modules and
code lines, the library by status. Each deep review logs them. Capability grows; what an agent must read should stay
flat or fall. On 2026-12-02: 516 lines to read at session start, 42 docs, 52 modules (8,461 lines), 10 skills, library 7
proven / 17 trial / 10 retired.

## Skills and tools improve too
A skill step that was skipped, or that misled, becomes one of three things:
- a sharper step in the skill;
- a check in `selftest`;
- a tool that does the step.

Two examples from the first audit: the bible fell behind, so `selftest` now compares dates; and agents without Claude
had no desk, so there is now `desk serve`. Proactive ideas live in `docs/improve.md` (backlog and ledger).

### Making or changing a skill
The method is Anthropic's skill-creator (Apache-2.0), pinned in `library/skills/skill-creator/` so every agent uses the
same version. Claude Code may also have it installed. Antigravity ships its own, built in (CLI 1.5.22, read on the
Studio 2026-12-03): the skill `agy-customizations` (`~/.gemini/antigravity-cli/builtin/skills/`), a guide to writing
skills, rules, plugins, hooks and MCP servers, and the command `/learn`, which proposes a rule or skill from the session
and saves it once approved. Both are good for the writing; neither tests a skill, so the test steps below apply in
every agent. Some of their default save places are read by Antigravity alone (`GEMINI.md`, `.agents/rules/<name>.md`,
`~/.gemini/config/`): put a skill in `.claude/skills/` (= `.agents/skills/`) and a rule in the doc agents read for its
topic. Follow skill-creator's SKILL.md, adapted:
- **Intent from the conversation.** The user's words are the spec: quote them in the skill as its reason. Ask the user
  only what needs their taste or decision, never to review test files.
- **Description**: what it does and when, a little pushy (skills tend to under-trigger), with at least one of the
  user's phrases in quotes, which is also in `GUIDE.md`; name the neighbouring skills it should not take over.
- **Body**: 60 lines at most; steps with their reasons, no capitals for emphasis; detail lives in the docs it points to
  (skill-creator's progressive disclosure, with our docs as the third level).
- **Test before it ships**: two or three realistic prompts in `.claude/skills/<name>/evals/evals.json`
  (skill-creator's format). Where subagents may be used, run each with the skill and with a baseline (no skill, or the
  old version) and grade them with `library/skills/skill-creator/agents/grader.md`; otherwise walk through them
  yourself one at a time (skill-creator → its claude.ai section). Fix every gap a walk-through shows. The `borrow`
  skill was made this way (three gaps found and fixed).
- **Triggering**: when a skill is seen to misfire (the user had to name it, or an agent skipped it), write 8–10
  should-trigger and 8–10 near-miss queries and, in Claude Code, run its description loop from
  `library/skills/skill-creator/` (`python -m scripts.run_loop`, as its SKILL.md says). It makes many `claude -p`
  runs, so only for a skill that misfired.
- **In the same change**: the `AGENTS.md` skills table, the phrases in `GUIDE.md`, then `python -m editor borrow
  validate` and `python -m editor selftest`.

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
- 2026-12-03: borrowing is new (skill `borrow`, `editor/borrow.py`, `library/skills/`): put it in the cold-start test,
  and try a second-opinion scanner on skill-creator (`improve/backlog.json` → qa.skill-scanner).
- 2026-12-02: the cold-start test predates the looks' versions, the shape rules, the merge gate and GitHub's check:
  run it on them. Then ask the user about parts not used yet (looks, practice drills, the scout).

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
