# User profile: video side

Same person as the audio repo (`docs/user-profile.md` there: goals, working style, sensitivities, decisions). This file
holds what concerns the picture. Quotes are verbatim. Newest decisions win; keep the history.

## Goals
- A brain that persists across sessions and agents: "since the env is temporary, I connected a repo so I can continue
  from any fresh session, new chat or even other agent".
- "the idea is continuous learning and adaptation, giving you references for editing styles I like, music scoring,
  visuals...etc a brain that constantly learns, saves reusables, creatively decides, learns from my feedback...etc so
  some time we arrive at the ultimate goal of finalizing a masterpiece in one shot".
- From the audio repo: the editor works "with code and my direction and taste" and receives raw, adjustable results
  (`docs/deliverable.md` there).

## Review tool (2026-12-01)
- Asked for "the UI for preview, the best one, so I can note, select...etc".
- Previews are "a rendered 480p video".
- Wants to "annotate on the video or frames themselves with bounding boxes, cycles...etc to communicate with you the
  feedback effectively", "a similar workflow I had with the audio re pacer". → Video Review Desk, round 0 test
  (`docs/review-desk.md`).

## Desk feedback, round 0 (desk test, 2026-12-01)
- Precision: all four marks (circle, box, arrow, pin) landed on the intended targets of frame 1750. No complaint about
  stepping or scrubbing speed.
- Wants **one note to relate several moments**: "what if one note needs to have multiple frames annotated? ... what if
  there is a relation one second with another one in 7 seconds or even more." → multi-frame marks (round 1).
- Wants **adjustable sections**: "it have to be a perfect selection on the first try, right now, i cant adjust the ends,
  I only have the choice to move each end by single frames, which is good for precise stuff of course" → draggable edge
  handles, picture follows the edge (round 1). Rule: anything the user sets on a timeline stays adjustable afterwards.
- Light tone in notes ("nice, supposed to be micro organisms? lol"); answer the question, keep it short.

## Taste data points (test clip, provisional: no rule until real footage agrees)
| round | what | pick / rating | words |
|---|---|---|---|
| r0 blind | opening title: A fade in from black 1.0 s vs B hard cut + 36 px slide-up in 0.35 s | **A** | (no reason given) |
| r0 rating | shot 2, 10 s slow colour-gradient drift | Too long | — |
| r0 rating | shot 4, 12 s Game-of-Life pattern, constant small movement | Feels right | "nice" |
→ First hint: a long hold works when something keeps moving in it; a slow abstract drift wears out sooner.

## Open (asked, not answered yet)
- First video, visual sources, render path (all code or also an editing-app export), first reference video.
