---
name: learn-from-feedback
description: Turn the user's feedback into lasting knowledge in this repo - after every review round (audio or video desk), blind test, or chat message where the user decides or reacts to something about pacing, picture, sound or the workflow. Exports raw feedback, updates the user profile, channel bible, pacing values, treatment rules, library status and lessons with evidence, re-validates detection changes, records the project checkpoint, and commits.
---

# Learn from feedback

Process: `docs/learning-loop.md`. The repo must get better with every video; nothing the user tells us should be lost
when the container goes away.

1. **Capture raw** (verbatim, no interpretation):
   - Review Desk: `ArtifactData list` notes + verdicts (+ votes), or `python -m editor desk notes` without Claude's
     artifacts → `projects/<p>/rounds/feedback_<range>.json`
     (`{source, notes:[...], verdicts:[...]}`; include ids, round, times, text, replies).
   - Chat decisions and reactions → append to `projects/<p>/rounds/blind_tests_and_chat_feedback.json` with the user's words.
2. **Update knowledge** (each change cites project + round + quote):
   - `docs/direction.md` → dictionary: every new word of the user's, what it means, the first moves (the class of the problem, not only a Don't).
   - `docs/user-profile.md`: decisions table, sensitivities, new preferences (newest wins, keep history).
   - `projects/<p>/direction.md`: what the round decided about this video's look (a look is per video); the channel's
     `bible.md`: what holds across its videos, and **one evidence-log line for every round** (`selftest` checks it).
   - `projects/<p>/picture/assets.json`: every new source in the round with source, licence and credit.
   - `docs/voice/pacing.md`: calibration table rows for every rated pause (designed → user → final); adjust principles only
     when the evidence repeats (mark "provisional" otherwise).
   - `docs/voice/treatment.md` / `docs/voice/upstream.md`: new source defects, thresholds, upstream advice.
   - `docs/lessons.md`: a numbered entry for every mistake we made (what happened, how found, rule, where in code).
   - `library/catalog.json`: promote (`trial` → `proven`) or retire reusables the round judged; log uses in `used_in`.
     Borrowed skills and tools too: a verdict on what one helped make is its evidence (skill `borrow` → step 5).
   - `docs/desks.md` / `review-desk/*.html`: UX feedback.
   - `docs/sound/`: anything about music and sound design.
   - `looks/`: when the user approves a video, or says a look is right, save its look as a candidate
     (`python -m editor.looks capture <p> --spec picture/<spec>.json --name "<a short evocative name>" --words "<their words>"`)
     and tell them in one line. Never from rejected work (`looks/README.md`). A video made *from* a look, approved,
     goes into that look only when the user asks (`python -m editor.looks update <slug> <p> --spec … --why "<their words>"`);
     if the tool says it moved away from the look's core, ask "update it, or keep this as a new look?" first.
   - `improve/backlog.json`: when a note shows a slow or weak *method* (not only a taste call), add an item, and
     close the items this round judged (`docs/improve.md`). At the end of a video, write `projects/<p>/retro.md`.
3. **Re-validate** if detection or rendering code changed: run the regression set (old user marks) and `pacer check`;
   record the numbers in the commit message.
4. **Checkpoint**: update `projects/<p>/project.json → status` (`stage`, `next`, `updated`) and `projects/<p>/README.md`
   (history row), so any session can resume (`python -m editor status`).
5. **Commit and push** on the working branch with a message that says what was learned.
