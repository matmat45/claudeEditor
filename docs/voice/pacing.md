# Pacing principles

Taste rules for the paceout, learned on Ma-Indar (Darija investigative explainer, 10.5 min). Values are pause lengths
from the end of one word to the start of the next (breaths excluded: they are removed). Each rule lists its evidence.
Revise with every voiceover; mark a value "confirmed" only after a user rating or note supports it.

## Why re-pace at all
TTS takes (Gemini) come out uniformly brisk: median pause 0.3 s, longest 1.7–2 s in 10.5 min; scene changes got no more
room than sentence breaks (0.4–1.1 s); directed slowdowns often did not happen (blocks directed "slow" came out at or above
the baseline 2.6 words/s). The listener map in the direction file says what each moment should do; the paceout makes the
audio do it.

## Principles
1. **Contrast is what gets felt.** Keep the brisk baseline; make the deliberate moments clearly different.
   Evidence: r1 added +0.1–0.5 s to ~35 pauses → "I didnt notice significant changes" (only the 2.2 s opener registered).
2. **Scene turns 2.5–4.0 s** — music-led breathers (title card, transition). Longest after the hook (3.5), before the
   big story turn (4.0) and before the conclusion (4.0). They are designed to hold music; judge them with the score.
   Evidence: r1 opener 2.2 s "didn't feel too long". Status: provisional until the score is in.
3. **Setup → beat → punch.** ~0.8–1.1 s before a punchline, blunt answer, key number or verdict; 1.2–1.8 s after it.
4. **Questions meant to hang:** ≥ 1.2 s (scene-ending ones 3.5–4 s). A rhetorical question answered at once: 0.6–0.8 s.
5. **Grief:** each death toll gets its own beat (~1.0 s inside a block, 1.4–1.6 s at a block end).
6. **Momentum passages** (lists, rapid-fire Q&A, panic): leave tight or tighten (≥ 0.3 s); never open them.
7. **Leave natural micro-phrasing (< 0.35 s) alone** unless a rule above applies.
8. **Commas inside a list deserve air when the items must be heard.** "فالخريطة، ‖ حي ولا عمالة. ‖ ومن": 0.75 s after the
   comma, 1.0 s after the sentence; the second pause a bit longer than the first. Evidence: r7 notes ("let the حي ولا
   عمالة sound natural and clear"; "second pause in relation to the first ... natural").
9. **When words run together and the moment feels rushed, a small beat (~0.25 s) helps** — but only a TTS line with a comma
   does it cleanly (r7, 7.7). Prefer asking for the regenerated line.

## Values that the user adjusted (calibration data)
| where | designed | user | final | round |
|---|---|---|---|---|
| 2.1 → 2.2 (into Al Haouz) | 1.6 | too long | 1.1 | r5 |
| 2.2 "2960 شهيد ‖ كانت" (death toll beat) | 1.0 | too long | 0.7 | r7 |
| 4.5 → 4.6 (after the town-crier analogy) | 0.9 | too short | 1.3 | r7 |
| 5.9 → 5.10 (rapid-fire → new question) | 0.8 | too short | 1.2 | r7 |
| 8.3 → 8.4 (silence after panic, before deadpan) | 2.6 | too long | 2.0 (v9, delivered) | r8 |
| 6.1 → 6.2 ("stop and think" → stat) | 1.0 at the real word boundary | placed by the user | 1.0 | r5 |

Reading so far: inside-scene beats after grave facts can be shorter than designed (0.7 s works for a death toll inside a
sentence); transitions into a new idea (analogy → next topic, Q&A → new question) want more room (1.2–1.3 s). Big silences
inside a dramatic sequence (2.6 s) are too long without music.

## Pause-rating steps
Too long ≈ −0.3 s (−25 % for pauses > 2 s); too short ≈ +0.4 s. The user's note with an amount always wins.

## Open questions (re-judge with the score: now composed to the picture, `docs/sound/scoring-in-code.md`)
- "Some feel a bit draggy" (r2) — which beats, once music is under them.
- Scene-break lengths with music.
