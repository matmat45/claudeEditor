# Picture: the engine and what we know so far

Provisional until the user has reacted on a desk. Evidence lives in the project rounds; taste rules move to the channel
bible once a round confirms them.

## The engine (`motion/`, Remotion 4, React)
A cut is data: `projects/<p>/picture/cut_vN.json`. `python -m editor cut` resolves word anchors to seconds, writes the
props, renders with Remotion (headless Chrome, `--public-dir projects/<p>/.cache`), mixes the voice with the cut's audio
clips in Python and muxes. Remotion licence: free for individuals and companies of up to 3 people (remotion.dev/license).

Shot kinds (`motion/src/shots.tsx`, `map.tsx`); each is a recipe, adapted per beat, never a stamp:
| kind | what | key fields |
|---|---|---|
| `board` | printed clippings (crops of screenshots) dropped on a dark desk; marker highlight, hand-drawn circle, underline or strike timed to words; date/place tags; a red string with a label between clippings | `items[{src, crop, w, x, y, rot, at, marks, stamp}]`, `links` |
| `photo` | full-frame photo with a slow camera move and a grade | `src, crop, cam, grade` |
| `video` | a source clip in its own time (e.g. the Ministry demo) | `src, from, cam` |
| `map` | Natural Earth countries (channel's point of view), camera in projected degrees, country fill, draw-on outline, pins with labels, expanding rings, place texts | `view{from,to}, highlight, draw, pins, rings, texts` |
| `tv` | a weather bulletin on an old screen, pulled back into a dark room | `title, ticker, zones, pull, zoom` |
| `count` | a number the voice says, with one tick per unit | `big, unit, ticks, tick0, tick1` |
| `type` | a sentence on the desk; a strike and a verdict line | `lines[{at, size, parts[{text, strike}]}]` |
| `chain` | the links of a chain, one missing and blinking | `links[{text, at, missing}]` |
Any shot can take `fadeIn`, `fadeOut`, `caption` (name tag) and `counter` (a number counting over the shot). The cut
takes `flashes` (2-frame white hits) and `fadeOut`. Camera: `cam {from:[scale, cx, cy], to:[...], ease}` with (cx, cy) the
point of the 1920×1080 content brought to the frame centre; every shot drifts slightly (deterministic "handheld").

## Ma-Indar picture v1 (round 1, 0:00–1:22): REJECTED whole
The user: "the entire thing is bad, looks amateurish, no premium taste at all, i couldn't leave any note because the entire thing was that bad, just scrap this try". Kept below as a record of what not to repeat; do not reuse this direction.

The direction that was proposed:
The user's lean: Johnny Harris ("thats what the video will dictate"). Taken from it: evidence on a desk, marker work on
documents, maps that move, numbers as events, cuts on the word. Made for this story rather than copied:
- **The alert as the visual system.** Amber (#f5b301) and red (#e0322b), the two alert tiers, are the only accents; the
  real Ma-Indar pop-up and tone are the hook's payoff ("سميتو ما إنذار") and the last image ("فثواني؟؟").
- **Time as the argument.** Dates are tagged on every clipping; "13 يوم" is counted, then drawn as a red string between
  the two headlines; years pile up for "لعقود"; the earthquake gets a date and minute.
- **Night-desk palette**: dark blue-charcoal desk, paper clippings, film grain, vignette, a slow drift on everything.
- Morocco's map is drawn from Natural Earth's **Morocco point-of-view** edition (whole territory, no internal line).
- Cut rate: 22 shots in 81.7 s (3.7 s average; 1.1 s on "الكارثة كتوقع / الناس كيتفاجؤو", 7.9 s on the Al Haouz map
  with its counter).
