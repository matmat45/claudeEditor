---
name: deep-review
description: Review the whole repo at the highest reasoning level and improve it - when the user asks for a "deep review", an audit, "review the repo", or the quick version "review the last chat" (steps Q1-Q5 only), "make sure everything is top tier", or `python -m editor status` says a deep review is due (after a project, every few weeks, or after many rounds). Runs the health checks, a cold-start test by another model family, reconciles docs with code and with what the user said, curates the library and sources, reads the ledger and backlog, writes the audit log, and merges.
---

# Deep review

Why and when: `docs/health.md` → deep reviews. Opus at max only: if the start-of-chat line names another model or level,
say so and wait for the user (lesson 84). Take your time: this is the session that catches what fast sessions miss.
"Review the last chat" is the quick version: only `docs/health.md` → the quick review (Q1-Q5), no cold read, no audit entry.

0. **Memory first**: `python -m editor review report`, then `review verify` (each earlier finding's fix still holds, and
   the canaries prove each guard still fires). A finding marked `recurred` means its fix did not close its class: go
   deeper than a patch. Read "For the next deep review" in `docs/health.md`.
1. **Health**: `python -m editor selftest` (full), `doctor`, `improve scoreboard`. Fix every problem first.
2. **Cold read by other eyes**: run the cold-start prompt (`docs/health.md` → audit log) with another model family.
   Claude reviewing: Antigravity on the Studio, read-only (how: the 2026-12-04 audit; its shell takes single commands, so
   say "read with view_file"). Antigravity reviewing: a fresh Claude session. Fix what it finds, or note why not; verify
   each claim yourself first (a cold reader can be wrong).
3. **Read what happened since the last review**:
   - **the chat records** of every working chat, from any agent (the user, 2026-12-03: "should deep review have latest
     chat records also from any agent?"). Claude: `list_sessions` (mine), then `list_events` with kinds `result`, paging
     back with `before_id` (a page is 100 events, mostly not results); each result names its user message (`get_event`
     gives the user's words) and carries the turn's time, cost and context size (`first_request_input_tokens`: a chat
     past about 400k tokens is one that has stopped reading the brain). Antigravity keeps its conversations on the
     machine it ran on (skill `conversations`); from elsewhere, an export in the Drive inbox. Look for the user's
     frustration, repeated asks, long waits, workarounds, skipped rules: each becomes a fix and a check;
   - each project's rounds and notes (verbatim), README history, `docs/lessons.md`: for each lesson since the last review,
     which check would have caught it? (a lesson with no guard is the ratchet still open);
   - `improve/ledger.jsonl` and `backlog.json`; "For the next deep review" in `docs/health.md`.
4. **Reconcile**: docs, skills and code against each other and against the user's latest words. Supersede, never delete.
   Every rule the user gave is where agents read it (the bible, `docs/picture-craft.md` / `docs/sound/`, the profile) and
   has a check in code where it can be one. Status is said once (`project.json`): no README or AGENTS copy.
5. **Notes that repeat old rules** are checks we did not run: turn each into a lint, a `selftest` check, a canary
   (`editor/review.py`) or a backlog item.
6. **The user's guide and handbook**: read `GUIDE.md` and every page of `handbook/` as the user would. Is every phrase,
   step, timing and promise still true? Trace each promise to the code or skill step that does it: a promise with nothing
   behind it is a slip (lesson 52). Is every change since the last review told in `handbook/whats-new.md`? One name for
   one thing. Every fact a page states about a system outside the repo (who can see the repo, a price, a limit, a menu
   name) is read from that system now, not from memory: the handbook said "private" about a public repo (lesson 80).
   Fix it, in plain words.
7. **Curate**:
   - `library/catalog.json`: promote or retire by evidence; duplicates merged; `where` paths and commands alive.
   - `library/sources.json`: licences still right; new sources vetted.
   - Borrowed skills and tools (`python -m editor borrow list`, `borrow check`): retire what verdicts judged or no video
     used; look for a ready-made answer to the backlog's open weaknesses (skill `borrow`).
   - `references/`: rules confirmed by a second reference become non-provisional. `looks/`: unused ones are offered to the
     user for deletion, never deleted silently.
   - **Simplify** (`docs/health.md` → growing without spaghetti): retire what nothing uses; merge what says the same
     twice; records under `## History`; lower a ceiling in `editor/selftest.py → BUDGET` when you distil.
   - **Parts the user has not used** across a few videos (drills, the scout, the looks): ask whether each still earns its
     place. Never retire one silently; most came from the user's ideas. Studio and Drive: `python -m editor storage`.
8. **Speed** (`docs/speed.md`): the scoreboard's trend and regressions, engines with suspects left in their profile,
   render loops outside `editor/engine.py`; do the three backlog items most worth it before the next video.
9. **Record**: the audit log entry in `docs/health.md` (`### YYYY-MM-DD: …`: found / fixed / open, the shape numbers next
   to the last review's: what an agent must read stays flat or falls). One line per finding:
   `python -m editor review add --class … --where … --what … --fix … --guard kind:ref --verify "<command>"`; a finding
   with no guard says why. Clear the breadcrumbs you handled; `status` counts from this date.
10. **Commit, `python -m editor checkpoint`, open a pull request, merge.** Tell the user in plain words what was wrong,
   what is fixed, and what still needs them.
