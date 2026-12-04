---
name: deep-review
description: Review the whole repo at the highest reasoning level and improve it - when the user asks for a "deep review", an audit, "review the repo", "make sure everything is top tier", or `python -m editor status` says a deep review is due (after a project, every few weeks, or after many rounds). Runs the health checks, a cold-start test by another model family, reconciles docs with code and with what the user said, curates the library and sources, reads the ledger and backlog, writes the audit log, and merges.
---

# Deep review

Why and when: `docs/health.md` → deep reviews. Take your time: this is the session that catches what fast sessions
miss.

1. **Health**: `python -m editor selftest` (full) and `python -m editor doctor`. Fix every problem first.
2. **Cold read by other eyes**: run the cold-start prompt (`docs/health.md` → audit log) with another model family.
   - Claude reviewing: Antigravity on the Studio, read-only allow-list (how: the 2026-12-02 audit).
   - Antigravity reviewing: a fresh Claude session.

   Fix what it finds, or note why not.
3. **Read what happened since the last review**:
   - **the chat records** of every working chat since then, from any agent (the user, 2026-12-03: "should deep review
     have latest chat records also from any agent?"). Claude: `list_sessions` (mine), then per session `list_events`
     with kinds `result` (each turn's answer, with its user message ids for `get_event`); the event times show the
     waits. Antigravity keeps its conversations on the machine it ran on (its built-in `conversations` skill); from
     elsewhere, ask the user to drop an export in the Drive inbox. Look for the user's frustration or confusion, asks
     repeated, long waits, workarounds, rules skipped: each becomes a fix and a check (as lessons 56–59 did);
   - each project's rounds and notes (verbatim), README history, `docs/lessons.md`;
   - `improve/ledger.jsonl` (are we faster?) and `improve/backlog.json`;
   - "For the next deep review" in `docs/health.md`.
4. **Reconcile**: docs, skills and code against each other and against the user's latest words. Supersede, never
   delete. Check that every rule the user gave is where agents read it:
   - the channel bible;
   - `docs/picture-craft.md` / `docs/sound/`;
   - the user profile;
   - and a check in code where it can be one.
5. **Notes that repeat old rules** are checks we did not run: turn each into a lint, a `selftest` check or a backlog
   item.
6. **The user's guide**: read `GUIDE.md` as the user would. Is every phrase, step, timing and promise still true?
   Trace each promise (something the brain does for the user) to the code or skill step that does it: a promise with
   nothing behind it is a slip (lesson 52; the READ ME's are checked by `kept_by`). One name for one thing: a word
   with two meanings confuses ("Studio" was the machine and the Drive folder). Fix it, in plain words.
7. **Curate**:
   - `library/catalog.json`: promote or retire by evidence; duplicates merged; `where` paths alive.
   - `library/sources.json`: licences still right; new sources vetted.
   - Borrowed skills and tools (`python -m editor borrow list`): `python -m editor borrow check` shows what moved
     upstream since our version (read it before taking any); retire what verdicts judged or no video used; look in the
     skill sources for a ready-made answer to the backlog's open weaknesses (skill `borrow`).
   - `references/`: rules confirmed by a second reference become non-provisional.
   - `looks/`: looks nobody used for a long time are offered to the user for deletion, never deleted silently.
   - **Simplify** (`docs/health.md` → growing without spaghetti): retire what nothing uses; merge what says the same
     thing twice; move records under `## History`; distil what agents must read, and lower its ceiling in
     `editor/selftest.py → BUDGET`.
   - **Parts the user has not used** across a few videos (practice drills, the scout, the looks): ask whether each
     still earns its place. Never retire one silently; most came from the user's ideas.
8. **Speed** (`docs/speed.md`): ledger trends per job against the budget, engines with suspects left in their profile,
   render loops outside `editor/engine.py`; do the three backlog items most worth it before the next video.
9. **Write the audit log entry** in `docs/health.md`: date heading `### YYYY-MM-DD: …`, then found / fixed / open, and
   the shape numbers (`python -m editor selftest --shape`) next to the last review's: what an agent must read should
   stay flat or fall while capabilities grow. Clear the breadcrumbs you handled; `status` counts from this date.
10. **Commit, `python -m editor checkpoint`, open a pull request, merge.** Tell the user in plain words what was wrong, what is fixed, and what still
   needs them.
