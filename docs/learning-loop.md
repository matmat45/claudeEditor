# Learning loop: how everything becomes knowledge

The user's intent (2026-12-01): "things need to constantly be improved from feedback, mistakes, problems ... adding
references for visuals i like, reusables that worked, removing reusables that maybe didnt work after all ... a curated
examples library ... naturally it will improve automatically the creative results". It covers "not only visuals, but
also pacing ... scoring and the audio side too. everything." This file says where each kind of input goes.

## Inputs and where they land
| input | captured in | becomes |
|---|---|---|
| desk notes, ratings, blind picks | `projects/<p>/rounds/` (verbatim, with ids) | rules in `docs/`, the channel bible, library status |
| chat decisions and reactions | `projects/<p>/rounds/blind_tests_and_chat_feedback.json` (the user's words) | same |
| a mistake we made | `docs/lessons.md` (numbered: what happened, how found, the rule, where in code) | a fix at the root + a test case |
| a defect in the source (take, footage) | `docs/voice/treatment.md`, `docs/voice/upstream.md` | prevention upstream |
| a reference the user admires | `references/` (skill `add-reference`) | measured values, provisional rules |
| a reusable that worked / failed | `library/catalog.json` (status with evidence) | promoted / retired |
| a channel-specific preference | `channels/<c>/bible.md` | that channel's defaults |
| a question the user asks about how the brain works | `docs/user-profile.md` (History, marked "asked", with its `GUIDE.md` section) | the answer in `GUIDE.md` and in the doc agents read (lesson 48) |
| a look the user approves, or asks to carry forward | `looks/` (`python -m editor.looks`) | inspiration on request; a new version on request |
| a technique the user wants learned | `practice/` (skill `practice`) | a technique card and a library tool |
| a desk or workflow problem | `docs/desks.md`, `review-desk/*.html`, `docs/workflow.md` | a better tool |
| my own observation: a slow step, a rework, a hand check, a better method found or engineered | `improve/backlog.json` (`docs/improve.md`) | a trial on the next task it fits, then adopted or dropped |
| how long each job took | `improve/ledger.jsonl` (builds log themselves) | the next bottleneck to attack |

This file is the reactive half: what the user and my mistakes teach. The proactive half, getting faster and better
on my own initiative, is `docs/improve.md`.

## Rules about rules
1. **Evidence travels with the rule**: project, round, the user's words (verbatim), and what was measured.
2. **One data point is not a rule.** Mark it provisional until a second video, rating or reference agrees. Test-clip
   results (desk-test) are the weakest evidence.
3. **Global or channel?** A rule goes to `docs/` when it is about craft or the user in general (a clipped word is always
   wrong), to the channel bible when it is about that channel (its audience, voice, the rejections its rounds taught), to
   the video's `direction.md` when it is about that video's look (a look is per video; kept ones go to `looks/`). When
   unsure, put it in the bible and promote it once a second channel agrees.
4. **Newest decision wins, history stays.** Supersede with a new entry; never delete one (lessons, profile, bibles).
5. **Re-validate** after changing detection or rendering code: the old user marks are the regression suite (below).
6. **Read feedback as a direction** (lesson 25): keep what was not criticised.

## Library curation (after every project, and whenever a reusable is judged)
- `trial` → `proven` when the user approved it in a round (cite it); `proven` → `retired` when it failed or the user
  turned away from it (keep the entry and the reason, so nobody brings it back blindly).
- Log every use in `used_in` (project, channel, date). Before reusing anything, check how often this channel already
  used it (`library/README.md` → anti-template rule).

## Regression set (voice, Ma-Indar)
7 inhale marks (round 5), 4 whispered endings (round 6), 10 word-final consonants, 8 artifact spots, the hum (round 7),
the تفكر closure: `projects/ma-indar/rounds/feedback_r5-r8.json`. A detection change must keep: inhales cleaned, endings
and words untouched (`pacer check` word integrity), artifacts cleaned.
Picture: the desk-test marks (`projects/desk-test/rounds/video/notes_r0.json`) check that marks land on the drawn targets.
