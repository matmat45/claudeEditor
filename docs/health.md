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
   - a channel bible is not older than that channel's round notes (full run only); where a project stands is said once
     (`project.json`, shown by `status`), so no README or AGENTS copy can fall behind it;
   - the brain loads itself: both agents' hooks exist, run and answer in time (`editor/brain.py`);
   - the backlog's fields have their types; every `python -m editor …` in a doc, a module docstring or a library entry
     is a command that exists; the findings ledger parses;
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

4. **The canaries** (`python -m editor review canaries`; GitHub runs them too): each guarded fault is planted in a scratch
   copy of the repo and `selftest` must object. A check nobody has seen fail is not yet a check: on 2026-12-04 the
   orphan-doc check turned out never to fire, and nothing had said so.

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
   setup, doctor and selftest (the setup contract); user-visible changes ↔ `GUIDE.md` and `handbook/whats-new.md`; the Studio layout ↔ the Drive
   layout section; each promise the READ ME makes ↔ what keeps it (`kept_by` in `editor/studio_layout.py`, lesson 52).
3. **The hooks, and the checks at every session start.** Hooks (`.claude/settings.json`, `.agents/hooks.json`) put the
   brain in front of the agent at the start of a chat, after a compaction and at every message, and ask for `checkpoint`
   before a turn that changed files ends (`editor/brain.py`; lesson 73). Then the checks:
   - `selftest` (offline): paths, commands, JSON, skills, staleness, privacy, outside facts (no setup page says whether
     the repo is public or private: the doctor prints it, lesson 80), code (one way to ask Colab for a machine,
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

Then GitHub's `brain health` check (the same full `selftest`, standard library only: the tells check and its canary need
ffmpeg and OpenCV, so they run in the agents' checkpoint, not there) must be green on the pull request before the merge:
`gh api repos/matmat45/claudeEditor/commits/<sha>/check-runs` (or `gh pr checks` where `gh` has full access). After a
direct push to `main`, look at the run on `main`. A red check is reproduced by running `python -m editor selftest` on
that commit: the output is the same. GitHub emails the user "Run failed" when it fails; they agreed (2026-12-02,
`docs/user-profile.md` → GitHub checks), so fix it and do not mention each email.

**Repository settings.** A Claude cloud session reaches GitHub through a proxy that refuses repository settings writes:
deleting or renaming a repo, its visibility (HTTP 403, "Repository settings writes are not permitted through this
proxy", 2026-12-03). Pull requests and merges work. When the user wants a settings change, say so and give them the
clicks on github.com (the repo's **Settings**). Whether the repo is public or private is the user's call: the doctor
prints it live (`repo_visibility`) and warns while it is public unless `studio.json → github.public_ok` records that they
chose it; no page states it (lesson 80, F-0032, F-0033).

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
- **The deep review**: a fresh session on **Opus at max effort** (the user, 2026-12-04: "the machinery deep review and
  improvements is opus 5.5 max's job not sonnet"; lesson 84). The first reply names the model; a deep review asked of
  another model is flagged by the hooks and waits for the user's word. Run it:
  - after each finished project, or every three weeks or so;
  - after a big new capability;
  - when `python -m editor status` says it is due (21 days or 5 review rounds since the last one);
  - or whenever something feels off.

  Skill `deep-review`.
- **Different eyes catch different things.** The cold-start test uses another model family than the reviewer: Claude
  reviews and Gemini cold-reads in Antigravity, or the other way round.
- **Breadcrumbs.** A normal session that notices something off but outside its task writes one line under "For the
  next deep review" below (or a backlog item), instead of letting it pass.

**Medium or low effort: when is it fine?** (the user, 2026-12-04: "is that fine? ... I am afraid that they might mess up
the brain".) Fine for *using* the brain, not for *rewriting* it. The brain carries the rules in code (hooks, gates,
budgets, refusals), so a lower level that runs a recipe, a build or a round is protected by them; what a check cannot see
is whether a sentence written into a rule is right. So:

| model and effort | may | may not |
|---|---|---|
| any model; low, medium | run recipes, builds, rounds and the inbox; process notes whose rules are written; append evidence (a lesson, a bible log line, a ledger or library status) | rewrite a rule, a skill, an engine or a check; settle a contradiction; retire anything |
| Opus, high | the above, and fix a defect met on the way (a doc, a tool, a new check) | restructure the brain; raise a reading ceiling |
| Opus, max (deep review, `review the last chat`) | everything: restructure, distil, retire, change ceilings, with the reason in the audit log | |

Designing a *new move* is design work too (`docs/direction.md`): at medium, follow the library's `craft.*` cards and say
"this needs a new move" rather than defaulting. A lower level that finds something it may not fix leaves a breadcrumb. The gate (`checkpoint`, GitHub's check) catches
structure at any level; the deep review reads meaning. To find out whether medium lands as well as high on a round, the
user tells which level a chat ran at and the round's README row says it: notes per round and the scoreboard decide.

**The quick review, "review the last chat"** (the user testing a lower level, or doubting a chat; the `deep-review` skill
points here). No cold read, no audit entry:
- Q1. **Which chat.** The newest `Claude-Session:` id in `git log origin/main --format=%B` that is not this chat's, or the
  newest merged pull requests (`gh api "repos/matmat45/claudeEditor/pulls?state=closed&sort=updated&direction=desc"`).
- Q2. **What it changed**: `git show --stat` of its commits. Flag every change inside the brain's own rules, skills,
  engines or checks (`AGENTS.md`, `.claude/`, `.agents/`, `editor/`, `pacer/`, `score/`, `GUIDE.md`, rules in `docs/`),
  which the table above reserves for high and max, and read each as the user would: does it read well, is it right?
- Q3. **Did the gate hold**: `python -m editor selftest`, and the `brain health` check on its pull requests.
- Q4. **Did it land**: the notes the round needed against the earlier rounds (`projects/<p>/rounds/*/notes_r*.json`) and
  the times in `python -m editor improve scoreboard`. Few notes and no flagged change: the level is fine for rounds.
- Q5. **Say it in plain words**: fine, or what to fix; the level goes in the round's README row.

## Parallel work: several projects, several agents (2026-12-04)
Any mix: Claude and Antigravity, two of each. The rules, each with its guard:
- **One agent per project**: a claim in the project's Drive working folder (`editor/claims.py`); `ready` takes it, the
  hooks show another holder, 3 idle hours free it, only the user says "take it over". It is a warning, not a lock.
- **One checkout per chat**: two chats in one folder share a working tree and an index; the hooks notice a second chat
  within half an hour and say so, and it uses `git worktree add ../claudeEditor-b -b <branch> origin/main`. Claude cloud chats each have their own.
- **Shared files cannot collide**: where a project stands is its `project.json` (and `status`), never `AGENTS.md`; the
  logs under `improve/` are append-only with git's union merge (`.gitattributes`); lesson numbers must be unique and in
  order (`selftest`: two chats that both wrote "75" are caught at the merge). Each project's files belong to the project; the brain's files (`docs/`, `editor/`, `library/`)
  change in small pull requests that are merged quickly.
- **One order for "the project touched last"**: `claims.rank` (date, last git change, name) serves `ready`, the hooks and
  `status`; two projects touched on the same day are never settled by directory order (lesson 82; `selftest` proves it).
- **A persistent checkout can fall behind main**: the start-of-chat hook fetches (8 s cap) and says how far behind and
  what changed (`brain.behind_note`), in both agents; Claude's container is cloned fresh. Nothing is pulled for the user:
  the agent does it, with a clean working tree.
- **Shared machines**: Colab's slots are one account's (an asker waits and tries again); `colab_gpu sweep` stops only what
  this chat started; the Studio's bridge runs commands side by side but has four cores (lesson 65).

## For the next deep review
(one line each: date, what was noticed, where)
- 2026-12-05: round 18 ran at Opus medium (the user chose it to test medium) and extended engines: `editor/sfx.py`, sfx kinds in
  `editor/plates.py`'s mix, JOINS in `projects/ma-indar/picture/r15_world.py`. Review them and the user's verdict on round 18.
- 2026-12-04: a new Studio needs Google's Antigravity installer (antigravity.google/docs/cli/install: the page may move);
  the handbook names the page, no copy of the script is kept. Check it still matches when a Studio is next made.
- 2026-12-04: the hooks' brief (`editor/brain.py`): too much or too little? Ask the user after a week; tune the quotas and the floor.
- 2026-12-04: effort levels: have the user say which level a round ran at (the round's README row); compare notes per round.
- 2026-12-04: run the Antigravity cold read again (prompt in the 2026-12-02 entry plus questions 7-14 of the 2026-12-04 one).
- 2026-12-04: ask whether practice drills, the looks and the scout still earn their place (none used yet).
- 2026-12-03: borrowing is new (skill `borrow`): put it in the cold-start test; a second-opinion scanner on skill-creator
  (`improve/backlog.json` → qa.skill-scanner).

## Audit log
### 2026-12-04 (evening): Opus at max reviews the Sonnet chat, and the editor's direction is rebuilt
Asked by the user, after finding that the afternoon's chat (the deep review above and pull requests #75-#80) had run on
Sonnet: "did it carry my earlier requests correctly? please backtrack along the way ... everything from the start", and
again: "taste lazy ... the direction and execution brain of this machinery is too dull, basic and rigid", with three
corrections: each video's style comes from its topic, the scout is a client showing an editor what to learn, looks can be
learned from someone else's video and drive a whole first cut.

**How it was done**: the models from the transcripts (this chat: 1,244 Sonnet replies 13:55-20:16, Opus since; the
Ma-Indar and brain-building chats configured Opus at max, 91 replies sampled, no fallback); every message the user sent
in that chat against what was done and what they were told; the six pull requests read (code first: storage, claims,
hooks, desks, Colab, checkpoint; then rules, guide and handbook); Antigravity's own hooks documentation recovered from the
transcript; round 17's first three minutes fetched from the desk and looked at (contact sheets at 1:02-1:26 and 2:14-2:46)
and screened (15, then 17 tells).

**Verdict on the Sonnet chat**: its engineering held (selftest, the scoreboard's 4.7 → 1.7, claims, the hooks, Colab's
scoped sweep, the desk's Notes to go, the handbook's facts); its judgment calls slipped, and are fixed: the Studio tidy-up
would have deleted the studies of the user's references (lesson 85); the taste question was answered "this is how it
works by design"; the direction layer drafted a fixed channel look; "should practice drills and looks stay?"; lesson 73
overstated the Antigravity test. None of it damaged a project or the user's files.

**Found and fixed** (F-0040 to F-0047 in `improve/findings.jsonl`):
- **The root of "taste lazy"** (lesson 83): process-only chat starts, a workflow that said "fix only clear errors ... let
  the user's notes direct anything finer", Don'ts with no do's, flat primitives (one ease, no depth, no motion blur), speed
  pressure, no direction per video. Now: the editor's stance opens every chat; each video opens with its direction; a
  watch-back pass and one proposal per round; "instead of" pairs; `editor/moves.py`; the tell `flash`; rule 7 says speed
  never comes out of the look.
- **The model guard** (lesson 84): every chat names its model and effort; a deep review asked of another model is flagged.
- **Learning from the client**: marked moments are drills by default, the scout's "Just sharing" is understood, "Whole look"
  added, `python -m editor.looks study`, one shot from a look, "then improve it" in every drill.
- **Pages corrected** so none says a channel has a fixed look (channels, the default bible, looks, the learning loop,
  practice, the guide, the handbook).

**Open**: the moves toolkit has not been used on a desk yet (backlog `craft.moves-toolkit`, `craft.treatment-reel`); the
reference studies wait to be archived to Drive (`storage.archive-reference-studies`); the scout's new choice reaches the
Studio with the next deploy; the user's decision on the repo's visibility (F-0033) is still theirs.

### 2026-12-04: the second deep review (after Ma-Indar video round 17; the user's twelve questions)
Asked by the user: "the AI often goes against the brain, it does not consult it or improve or anything ... should I always
include in a prompt and every message/reply to look at the brain?" and eleven more: several projects at once in any mix
of agents, the Studio's storage, continuing between Claude and Antigravity, medium or lower effort, redundancy, whether the
deep review keeps a journal, whether the speed machinery and the whole brain truly self-improve, whether it learns taste
from the inbox and not only copies, what happens after the scout and with twenty items, and when a project ends.
Answers: `GUIDE.md` §3, §5, §6, §7, §8, §10 (asked entries in `docs/user-profile.md`).

**How it was done**: `selftest` and the doctor first (clean); the last working chat read through `list_events` (the last
three of its six turns in full, lessons 57-72 for the rest: its requests carried 360-640k tokens of context, a turn took
22-30 minutes, $116 at list price); a cold read of the repo by Gemini 4 Neon (xhigh, 9 min) and Carbon (high, 14 min) on the
Studio, read-only (the first attempt returned nothing: Antigravity's headless shell takes single commands, so the prompt
says "read with view_file"); 11 guards tested by planting faults; the Studio measured; the hooks tested end to end in a
real Claude Code process and a real Antigravity process.

**Found and fixed** (24 findings in `improve/findings.jsonl`, each with its guard and a command that proves it):
- **The brain never loaded itself** (lesson 73): no hook in either agent, so a rule was followed only if remembered. Now
  hooks (`editor/brain.py`) at the start, after a compaction, on every message, and a closeout gate before a turn that
  changed files ends. The first command of every chat skipped Colab and the Studio for the current stage (lesson 78).
- **Nothing made "one agent per project" true, and almost everything was shared** (lesson 76): claims, an undated
  `AGENTS.md`, union merges, lesson-number check, a safe merge rule, `colab sweep` scoped to the chat's own machines.
- **"Every version is kept" was not done since round 8** (lesson 74): none of rounds 9-17 reached Drive; the desk counter
  said 9. `editor round` now keeps each render; the gap is recorded as lost.
- **The Studio kept everything** (lesson 77): 31 GB; `editor/storage.py` with rules, a report and `close`; the cleaning
  waits for the user's word (1.3 GB is ready now).
- **Notes could not leave a claude.ai page** (lesson 79): "Notes to go", `desk import`.
- **Guards that could not fire** (lesson 75): the orphan-doc check, commands in docstrings and the library, backlog types;
  14 canaries now prove the guards fire, GitHub runs them.
- **The guide was too tight for what the user asks** (follow-up, same day): `handbook/` now holds ten short pages in plain
  words (setting up Antigravity, a new Studio and the scout, a normal day, two projects, teaching it, best habits,
  finishing, when something is off, `whats-new.md`); `selftest` checks their paths, commands, size and index, the
  checkpoint asks for a line in `whats-new.md` when the user would notice a change, and this review step rereads them.
- Smaller, from the cold read: a contradiction (grain on every frame vs lesson 68), stale timings and statuses in five
  places, a retired tool standing proven, a reference tool that asked Hydrogen to listen (lesson 61) and ran six jobs
  (lesson 65), a preview path, an import list, a social-link contradiction.
- Redundancy: a 9-word shingle scan of 68 documents found no duplicated passage except by design (a template and its
  instance, the user's quoted words); the duplicates that mattered were meanings, not words: where a project stands was
  said in five places, now once (`project.json`, shown by `status`).

**Is the deep review itself efficient and effective?** It found things no check could: 14 of the 24 by the cold read, 6 from
the user's questions, 4 by itself, and it found three guards that could not fire. Its weak points, now addressed: it had no
memory (one prose entry; now the findings ledger, `review verify`, `recur`), reading a chat was slow (a page of 100 events
holds one result; the skill now says how), and it trusted guards it had never seen fail (the canaries). Still true: it takes
a max-effort chat of a few hours, and it cannot see meaning (a rule that reads well and is wrong).

**Open**: (1) the user's word on cleaning the Studio ("clean the Studio", or "always"); (2) the effort levels are a policy,
not evidence: one round at medium, told to the assistant, will say; (3) rounds 9-17's renders are lost: round 18's must land
in Drive (`kept.json`); (4) the hooks' brief may be too much or too little: judge after a week, tune `editor/brain.py`
(quotas, floor); (5) practice drills and looks: none used yet, ask whether they still earn their place; (6) the Antigravity
cold read should be run again on the new state: its answers to questions 7-14 should now exist.

Shape numbers (`python -m editor selftest --shape`): 2026-12-02: 516 lines to read at session start, 42 docs, 52 modules
(8,461 lines), 10 skills, library 7 proven / 17 trial / 10 retired. Before this review: 559, 43, 72 (13,547), 11, 7/22/13.
After: 561, 53 docs (ten are the handbook, which the assistants do not have to read), 77 modules (15,536 lines), 11 skills,
6/22/14. What an agent must read stayed flat (+2 lines) while five modules and the loops above were added: the AGENTS
"Current state" went, the guide was distilled to make room.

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
