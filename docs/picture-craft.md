# Picture craft: rules for every cut (phone first)

The user's brief (2026-12-01): "think as a pro editor with creative eye that takes the viewers attention map into
consideration and optimize for small mobile screens ... reduce eye fatigue, and immerse viewers with good transitions,
no frantic cuts ... with good pacing so watching and understanding feels effortless."
Sources: Hydrogen research r3 (`projects/ma-indar/research/r3/attention_mobile.md`, `texture_life.md`,
`photo_treatment.md`, `arabic_type.md`); reference set 1 (`references/picture/2026-12-01_set-1.md`). Marked
**measured** where a study or spec gives the number, otherwise rule of thumb. Limits, checked on every cut before
the desk (`qc`, stock tells included); how to make a cut *good*: `docs/direction.md`. A rule broken on purpose is named.

## Attention
- **One active vector**: at any instant only one element moves fast or carries peak contrast. 3 elements per frame is
  the phone ideal, 4 the norm (arrivals staggered 50–100 ms), 5 the ceiling.
- **Eye-trace across cuts**: put shot B's point of interest where shot A's ended, or lead the eye there before the cut
  (a line, a look, a moving object). An unguided jump costs ~350–750 ms of reorientation (**measured**) — half a short
  shot. Crossing the eye on purpose only for shock.
- **Keep anchors central** on fast stretches (the "crosshair" practice): consecutive focal points in the same zone.
- **Progressive disclosure**: a label, highlight or number appears on the word that names it (signalling and
  contiguity effects, **measured**), next to what it labels, not in a legend.

## Pace
- Visual change every 1.5–3 s on average (reference channels: medians 0.5–3.4 s; set 1), with 5–10+ s breathing shots
  where the voice explains or the place matters. **A change is mostly inside a shot**, not a new clip (lesson 66). Hold longer on wide/cluttered frames, shorter on clean close-ups
  (**measured**, Cutting).
- No frantic stretch: fast cuts (< 1 s) come in short bursts with a reason (a montage, a list), then a long hold.
- Fast voice (> 170 wpm) + < 1.5 s shots + busy graphics = fatigue on a phone: lower one of the three.

## Transitions
- Every transition is motivated: a match on text/object position, shape or colour; a push through space; a whip
  (4–8 frames at 24/25 fps, peak speed on the cut); a light-wipe only at a chapter turn.
- **A cut-in needs a reason** (Ma-Indar video r9, provisional): a cut to a closer frame emphasises (an action, an emotion,
  the subject among distractions, a beat or a joke). On a still whose subject is already clear, with no beat, it reads as
  unexpected: let one move carry it (Nassif r9 option c, rejected: "there is no emotional beat or joke or anything that
  requires such cut to happen on a still").
- **Camera moves**: slow drift/push on stills (a frame width in ≥ 7 s); anything between 1 and 5 s per frame width
  judders — go slower or whip. Gentle float, not shake.
- **Luminance**: no dark→white hard cuts over large areas; 2–3 frame dissolves for big jumps; never > 3 flashes/s
  (ITU-R BT.1702 / WCAG, **spec**); calm saturated reds in montages. Dark/matte grounds with local light.

## Text on a phone
- Body/caption type ≥ 5% of frame height (≥ 54 px on 1080p); titles much larger. Inner margin 5–10%; keep the bottom
  15–20% and the bottom-right corner clear of key text (player UI, timestamp).
- Reading time: ≤ 15–17 characters/s (**spec**, Netflix/BBC ceilings 20); lower-thirds of 2–7 words hold 2–3 s; title
  cards 3–4 s; never under 1 s of fully readable time (animation in/out not counted).
- Arabic: Western digits (0–9) for Moroccan viewers; never mix digit systems. No tracking on connected Arabic; animate
  whole words (right to left), not letters. Arabic optically ~10–20% larger than an equivalent Latin/numeral label.
- Display face with character for titles (1–4 words); a disciplined text face for labels; never a UI default as the
  display face (r2: "the font of arabic feels cheap, its just default"). Candidates and licences:
  `projects/ma-indar/research/r3/arabic_type.md`.

## Surface (why frames feel alive, set 1 + r3)
- **Source of each layer** (the user, r3): what code can do is done in code (grain, halation, bloom, light leaks, gate
  weave, vignette, scanlines), procedural and seeded per frame. Surfaces (paper, fibre, print) come from **real scans**
  with a commercial licence. Image generation is for illustration and missing scenes, never textures or light effects.
- No stock-documentary clichés: wooden desk, print-on-desk, polaroids, cork board and red string, generic dust packs.
- **Material is chosen for a shot, never put on every frame** (lesson 68; replaces "every frame has a material", r3-r5:
  grain and glow everywhere "makes the video look low res ... my eyes feel a fatigue"). The default finish is `clean`
  (local contrast, a light sharpen, no grain). A shot that calls for a surface gets it, with the reason in the brief:
  paper texture (Multiply/Soft Light 15–30%), grain (20–40% Overlay) and gate weave on archive, halation (15–35%).
- Depth: stills separated into planes (depth map + segmentation + inpainted background) with a slow camera and shallow
  depth of field; cut-outs carry soft contact shadows (opacity 35–60%, softness 30–60 px).
- Light: a slow light sweep or lamp falloff across documents and prints; never evenly lit flat cards.
- Photos are objects: a print on a surface, a cut-out on paper, an archive frame with its gate — never a rectangle
  pasted on a flat colour.

## Sound with the cut
- J/L cuts: 0.5–1.5 s for ordinary scene changes, 2–5 s of ambience to bridge places or chapters.
- Every visible arrival has its own small sound on the frame (paper, click, marker, whoosh); room tone under all edits;
  risers of 2–4 s only into chapter turns, cut at the peak. Silence *of the music* is a tool (Johnny Harris: 19–23% of
  an opening with no music bed): the voice and the scene's own sound carry those stretches. Silence of *everything*
  is not (round 4, below): there must be no dead air.

## Sound under the voice (Ma-Indar r5, 2026-12-02, provisional)
- Every sound that is not the narrator (clip sound, wind, room tone, effects) sits on one bus that ducks under the
  voice (sidechain; `editor/plates.py`, spec `duck`). Found by Hydrogen QA: the CCTV rumble masked "حتى جا زلزال الحوز";
  after ducking, the second pass found the sound clean.
- Beds are low-passed (3.5 kHz) and quiet (−37 to −43 dB): on phone speakers a bright bed reads as hiss.
- The mix fades out over the last 0.6 s instead of stopping on the last word.
- Labels over bright footage (sand, concrete, mist) get a strong shadow and a soft radial scrim, never a box.

## From video round 3 (Ma-Indar, 2026-12-02, provisional)
- **Institutional material is remastered, not shown**: an official alert, a communiqué, a slide → rebuilt in our type,
  same words and structure, no device chrome or badges (the user: "will still look like original but just better with
  no clutter").
- **Big moves get time**: a map pull-back of 2.4× runs ~8.6 s under the alert and the title as one shot; 2.3× in 2.9 s
  read as "frantic, not seamless".
- **Satellite imagery is graded**: near-black, slightly cool land, warm sodium lights, a fine warm outline; no source tint.
- **Title blocks**: Arabic titles align right; a kicker (date) sits above the title with a gap of at least 0.3 em, never
  below where descenders reach.
- **Music from the first full draft**: the user wants it to feel pacing. Music under the voice stays sparse (≤ 2.5
  onsets/s), about 19 dB under the voice, with a softer duck than the effects bus. *Superseded in round 4:* the stock
  tracks were retired (scores are composed in code), and "a hard stop before an impact lands as weight" (a Hydrogen
  claim) was wrong: the user found the stop "weird and frantic" (below).

## From video round 4 (Ma-Indar, 2026-12-02, provisional)
- **No PowerPoint**: no counting numbers, no title slides, no typed quotes the narrator is saying. Text only for what
  the picture cannot say (place and date, a person's name and role).
- **No dead air**: a drop is short and earned by what precedes it; a reverb tail, a pedal or the scene's own sound
  carries it.

