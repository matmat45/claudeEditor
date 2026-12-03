# Score attempts 2026 (Ma-Indar, rounds 9–14)

> **Archive (2026-12-01).** This is the record of the score step as it ran in the re-pacer repo (rounds 9–14 on
> Ma-Indar), kept for what it taught. The engine it names (`pacer/score/`, `pacer libs`, plans, palettes) was not carried
> into this repo; it was left in the re-pacer repo, which the user chose to delete (2026-12-03), so this record is
> what remains. Current approach: sound is designed with the picture (`docs/sound/scoring-in-code.md`,
> `docs/workflow.md` stage 3).


Designed with the user step by step, like the voice: propose, render, they listen on the Review Desk, learn.
Status: **sketch 3 rejected (round 11)**, after sketch 2 (r10, "frantic") and sketch 1 (r9, "cheap"). Research done
(below); proposed change of approach: professionally produced music (AI generation from our spotting plan, or library
tracks with stems), with spotting, editing, sound design and mix in code. Sketch 4 (round 12): Scott Buckley's tracks retargeted to the story by code.

## The user's requirements
- Built **in code** (synthesised here, not library music): "you should make the in code".
- "make sure it sounds **expensive**".
- "**no mickey mousing** of course" — the music supports the arc and the attention map; it does not imitate words or hit
  every event.
- Purpose: "scored with music to **enforce the pacing and immerse the listener**".
- The user has reference tracks in mind but wants to hear Claude's first attempt before sharing them.

## Method (sketch 1)
- **Plan vs palette.** A plan (`projects/<p>/score/plan_*.json`) holds structure, harmony, intensity lanes per layer,
  pulse regions, motif statements, hits and risers. A palette (`score/palettes.json`) maps the layers (bed, low, pulse,
  motif, air, hit, riser) to instruments and levels. Comparing palettes on one plan isolates the sound.
- **Anchors.** Plan times are anchors on the voice markers (`block:2.8`, `block_end:2.10`, `room:1`, `scene:3`, `+offset`),
  so the score follows pacing edits automatically.
- **Anti-mickey-mousing rules used:** chords change only on block boundaries and pauses; intensity follows the listener
  map (energy per block), not words; the pulse runs at a steady tempo (84 BPM) in momentum sections; the motif plays in
  music rooms and after a realization, never over a key line; hits only at scene turns (music rooms).
- **Music rooms** (the 2.5–4 s scene breaks): riser → hit on the break → motif → decay into the next scene.
- **Level rule:** music sits **17 dB under the voice while it speaks** (K-weighted 1 s levels, median), ducked 4 dB more
  under speech (attack 80 ms, release 600 ms), EQ pocket −3 dB at 2.6 kHz, rises in music rooms. Mix −14 LUFS, −1 dBFS.
- **Engine** (`pacer/score/`): PolyBLEP saw pads (5 detuned voices, drift, chorus, time-varying low-pass), bowed string
  ensembles (6 detuned saws, delayed vibrato, bow noise, body resonances), felt piano (inharmonic additive, 3 strings,
  two-stage decay, hammer), Karplus-Strong plucks (exact tuning), soft FM bell, sub, booms, risers, cymbal swells, air and
  shimmer; stereo hall IR (decorrelated, frequency-dependent decay, early reflections); glue compression; limiter.
  Deterministic (per-event seeds): the CLI reproduces a render bit-exactly.
- Render: `python -m pacer score <p> --ver vN --plan score/plan.json --palette A --name NAME` → stems per layer +
  reverb stem, music (ducked) and mix with the voice in `renders/score/`.

## Sketch 1 — palettes
- **A (atmospheric electronic):** pads, sub, synth plucks through a ping-pong delay, glass bell motif, air/shimmer,
  synth booms, noise risers.
- **B (hybrid cinematic):** string ensemble, low strings, pizzicato ostinato, felt piano motif, string tremolo, taiko
  hits, cymbal swells.
The user picks blind (the key is revealed after the pick).

## What engine-building taught (before the user listened)
- Calibrate music level on **perceived loudness** (K-weighted), not RMS: A's sub made RMS-matched A sound quieter in the
  midrange than B.
- Match palettes in the music rooms too (A's and B's peak moments now within 2 dB) or the blind pick is biased.
- Every note tail must end silent: an FM bell or boom cut at 37 % / 10 % amplitude clicks or thumps (`_place` fades any
  audible tail).
- Bright FM bells (index 3, partials to 7 kHz) read "DX7 glass"; softened to index 1.6 → 0.25 with a 3.5 kHz ceiling.
- Saw strings above 4 kHz compete with the voice's presence and sound buzzy; strings low-passed (4.2 kHz highs) and the
  bus brightness lane capped at 5.2 kHz. Pizzicato excitation at 1.5 kHz with a 5 ms attack to avoid clicky onsets.

## Sketch 1 result (round 9): rejected, no pick
"yeah it does sound cheap, but that is not the only problem ... a constant track might cause fatigue no, it should serve
as pacing and attention reset to keep viewer engaged and to serve a polished premium experience, like what james jani,
jhonny harris, Sam Ellis and a bunch of other channels that offer good sound candy."
Two problems, both on our side:
1. **Sound:** strings, piano and pizz built from oscillators and sine partials; basic home-made synth DSP and reverb.
2. **Structure:** one continuous bed (pad + pulse) for 2:14, which fatigues and never resets attention.

## Spotting (from r10; supersedes the r9 rules below)
- **The score is continuous** under the narration: one evolving piece, music present nearly all the time.
- **Attention resets come from change, not silence**: a new section (texture, instrumentation, rhythm, harmony, tempo)
  at chapter and paragraph turns; intensity rising and falling with the listener map; under a key line the music
  **thins** (down to a drone or a single sustained layer) instead of stopping.
- **Sections hand off without gaps**: overlap, or bridge with a swell, riser, hit, reverse or the old section's tail
  under the new one's entry.
- **Full stops are rare, motivated and designed** (a hit or sting, then a reverb tail into silence) and only where the
  story truly needs one: a handful per video at most. The Ma-Indar excerpt (0:00–2:17) gets none.
- Counter-example, sketch 2: 5 stops in 2:17 (cut 0:13, tape stop 1:17, cut 1:51, plus music out 0:20–0:37 and
  1:22–1:44), music 66 % of the time. User: "full of awkward frantic cuts ... it does not feel natural".

## Spotting (from r9, superseded in r10): cues, not a bed
- Each cue has one job (hook tension, momentum through evidence, weight after a realization) and starts and ends on
  purpose.
- ~~Silence is a tool: dry voice between cues; the music drops out just before a key line so the line lands alone.~~
  Rejected in r10: overused, it made the score frantic.
- A new colour or tempo at each chapter turn resets the ear.
- Turns carry the "sound candy": riser / whoosh / reverse swell / impact / sub drop / hard stop.
- ~~Starting point to test: music under roughly half to two-thirds of the runtime, not all of it.~~ Rejected in r10.
- Contextual sound design where the story offers it (Ma-Indar: the phone alert sound the video is about).

## Sound sources: the options (explained to the user in r9)
- **Synth-native, studio-grade engines.** For genres that are synthesis by nature (dark electronic pulse, ambient drone,
  analog-synth scores) code can reach professional quality; sketch 1 fell short on DSP craft, not on the idea. Tools:
  DawDreamer (DAW in Python: MIDI, automation, plugin hosting, Faust), Faust libraries (analog-modelled filters, zita
  reverb), pedalboard (studio effects), impulse responses of real rooms. Verified in the container: dawdreamer 0.9.0 and
  pedalboard 0.9.26 install from PyPI and render headless (Faust saw → Moog filter → zita reverb).
- **Sampled instruments played by our code** (the DAW producer's way): recorded single notes at several dynamics with
  round robins, triggered from the MIDI our plan writes. Composition, voicing, timing, automation and mix stay ours.
  Free libraries with commercial-use licences exist (VSCO 2 Community Edition: CC0; Salamander Grand Piano: CC-BY);
  check every licence before use and record it in `sfx/library.json` / the session. Paid libraries (Kontakt, Spitfire)
  need their own player apps, which do not run here.
- **Hybrid + resampling:** synth pulses and textures with a few real instruments, plus recordings turned into new sounds
  (a stretched piano note as a pad, reversed swells, granular textures, tape saturation).
- **Sound candy:** transitions and punctuation designed in code, better with raw recordings (CC0 field recordings,
  foley) as material.
- **Not used:** finished stock tracks cut to the voice. The user rejects it ("isn't it just traditional editing?"), and it
  gives the editor no control.
- Downloads: freesound.org, archive.org and sfzinstruments.github.io answer from the container; GitHub release
  downloads were refused by the proxy (403) on 2026-11-30.

## Sketch 2 (round 10): cues + recorded material + studio engines
Made without references, on the user's go ("go, start without references").
- **Plan** `projects/ma-indar/score/plan_r2_cues.json` (0:00–2:17): 5 cues, each with one job:
  1 hook tension (tick at 120, drone, pad, low pulse, tremolo; **cut** at 13.18 so the question "واش صدفة..." lands dry);
  2 Al Haouz weight and the resolve (rubato drone, pad, frozen-piano texture, piano notes only in the speech pauses;
  decays at the end of 2.3); 3 planning momentum (96 BPM 8th pulse, darkens with the floods, 16th arp; **tape stop**
  before the missing-link question); 4 evidence (84 BPM tick and pulse; **cut** before "والتاريخ فوقهم؟" and the dates);
  5 connect the dots (16th build), the pulse drops for the verdict, resolves to D major into the scene break.
  Dry: the backstory 2.1 (0:20–0:37), the plan and the minister 2.6–2.7 (1:22–1:44), the question and dates 2.9.
  Music share 66 %.
- **Transitions**: impact + alert motif after the hook question (room 1), reverse swells into 2.2 and 2.10, whoosh into
  2.4, soft boom after the missing-link question, riser into 2.8, softer impact + resolved motif in room 2; `clear`
  points make sure 2.1's first words and scene 3 start dry.
- **Alert motif**: a whole-step dyad (D5+E5) pulsing long-short-short-long, like a phone emergency alert; the second
  statement resolves to D5+F#5.
- **Directions** (`score/palettes_v2.json`, blind key: A = electronic, B = hybrid organic):
  A: Faust synth voices (drifting saw stacks, ladder filters), designed ticks, synthetic impacts and risers.
  B: VSCO 2 CE string sections (sustain, spiccato, tremolo), upright piano, harp, timpani, bass drum, gong, cymbal
  crescendos, under a synth sub and pulse.
- **Engine v2** (`pacer/score/`): `cues.py` (plan -> per-cue stems, fx stem, music, mix, log), `sampler.py` (SFZ
  player: velocity layers, round robins, granular sustain), `synth.py` (Faust voices via DawDreamer), `design.py`
  (Dragonfly hall/plate via pedalboard, tape stop, impacts, swells, risers, whooshes, ticks, freeze), `library.py`
  (sources, licences, credits, tuning check). CLI: `python -m pacer cues <p> --ver v9 --plan score/plan_r2_cues.json
  --palette A --name sk2_A` (deterministic: two runs give the same sha1).
- **Levels**: each cue is set to a level from the plan (median K-weighted, `CUE_REF` + cue `gain_db`); each event to a
  level above that reference (`EVENT_LEVEL`: impact +13, boom +8, riser +4, swell +3, whoosh +1, motif +9 dB). The
  palette only sets the balance inside a cue. Result: A and B within 2 dB at every compared moment (hook, rooms,
  swells, boom, each cue); music 16.3 dB under the voice while both play; rooms peak ~5 dB under the voice level.

### What engine-building taught (before the user listened)
- The sampler transposed in the wrong direction: notes on the recorded key centres were right, every other note was
  off by twice its distance (viola +401 cents, violin −199). Caught by measuring the pitch of every instrument across
  its range; now `python -m pacer libs` runs that check (lesson 22).
- Palette gains do not level-match transitions: A's impacts and swells came out 9–18 dB louder than B's. Levels now come
  from the plan (above). Same for cues (A's hook was 3 dB hotter).
- A's synth subs were ~20 dB heavier than B's below 60 Hz (K-weighting ignores sub, so the calibration let it through):
  sub oscillators lowered 8 dB, pad and pluck opened a little (A measured very dark: presence −36 dB vs the voice).
- Generated sounds (sub drop, tom, ticks) ended mid-decay: a click at a boom's end; every generated sound now ends
  with a fade (lesson 19 applied to the new generators).

## Sketch 3 (round 11): one continuous, composed score
Shape described to the user before rendering (lesson 25); the user confirmed what they meant: "a track with no
variation, it does not carry the pacing and changes energy and emotion ... it requires creative composing".
- **Plan** `score/plan_r3_continuous.json`: 7 sections that overlap (each decays 1.5–2.5 s into the next), music 100 %
  of the excerpt, lowest point −44 / −48 dBFS (the Al Haouz entry). Hook (120 BPM tick, i–VI–iv–V over a D pedal, the V
  held thin under the question, resolved by the hit) · backstory (72 BPM soft piano ostinato, i–VI–III–VII) · Al Haouz
  (rubato, low piano theme in the speech pauses, resolving to F–C) · planning (96 BPM pulse; the theme on top darkens
  with the floods A–D–E–E♭–D–B♭–A; thins to a held A chord under the question) · the plan and the minister (same grid,
  half-density pulse, lift to F major) · evidence (84 BPM tick and pulse; thins to a held A chord with high strings under
  the question and the dates) · connect the dots (16ths, rising line D–G–F–B♭–C–E), the rhythm releases for the
  verdict, D major in the scene break, settling low into scene 3.
- **Theme** from the alert interval (A–D–E–D, a whole step at its heart), developed per section.
- **Dynamics are composed in the plan** (`shape` per cue: segment levels in dB): hook −31.6, backstory −34.7, Al Haouz
  −37.8, resolve −34.7, planning −33, floods −31, thin −36, plan −34.5, evidence −30.7, thin −34.5, dots −30.5, verdict
  −31.5, rooms −22, scene 3 −36 (dBFS, K-weighted medians of the music under the mix). Thin moments sit 4–5 dB under
  their surroundings. A and B match within 1.7 dB in every section.
- New roles: `melody` (A: soft synth lead with delay; B: violin section legato doubled by piano) and `ostinato`
  (A: pluck with delay; B: upright piano). Palettes `score/palettes_v3.json`.

## Sketch 3 result (round 11): rejected, both directions
"that drone becomes annoying the longer it goes, it still does not feel premium at all, please do research, gain
insights and taste, maybe you approaching this incorrectly". Measured afterwards: drone layer under 126 of 137 s;
< 1 % of the energy above 2 kHz; A 71 % below 250 Hz; B 29 % in 250–500 Hz; music 16 dB under the voice.

## Research (r11): how the channels the user admires get premium music
Sources are mostly practitioners' own words and vendor guides; treat numbers from vendors as starting points to test.
- **Johnny Harris, "How I Use Music" (2019, sponsored by Musicbed)**: music falls in two buckets, *thinking music*
  ("allows the viewer to be more focused on what you're saying"; "anything with beats is often thinking") and *feeling
  music* (ambient, cinematic: for emotional or personal moments and climaxes). Rules: "earning the feelings of your
  viewer"; "don't unfairly use emotional music when the story doesn't warrant it", which "cheapens your video"; don't
  open with emotional music on a non-emotional topic; alternate thinking and feeling scenes "just as the viewers brain is
  getting tired", "not some mathematical formula". He searches a library (Musicbed) by genre and mood, and checks
  waveforms for build-ups. https://rosetta.to/u/johnnyharris/how-i-use-music-thoughts-on-the-creative-power-of-music
- **Vox (Phil Edwards)**: searches a production library by composer and uses "similar tracks" to get "a coherent
  playlist" for an 8–15 minute video; finding and editing music can take "a full day". Vox also has an in-house composer
  for some work. https://music.copyright.com/blog/meet-your-storyteller/meet-your-storyteller-phil-edwards-of-vox-media
- **NPR Training, "Score!"**: avoid music so busy it competes with the voices; avoid vocals under narration; slow or
  ambient cues for focus, faster music for urgency; words can land on the beat so music and narration feel integrated;
  generic electronic ambient is a default to resist. (Article returned 503 when fetched; points from search summaries.)
- **Explainer mixing guide (Foximusic, vendor blog, 2026)**: music 20–25 dB under the voice during speech; ducking
  −14 to −18 dB (Premiere) with 300–450 ms fades; carve 1.5–3.5 kHz by 2.5–4 dB; avoid "muddy low-mid droning sounds that
  sit between 250 Hz and 500 Hz"; lo-fi grooves (75–88 BPM) keep long explanations engaging "without inducing listening
  fatigue"; short percussive notes (marimba, pizzicato) "add rhythm without sustaining continuous harmonic frequencies
  that cloud speech"; avoid brass swells, taiko, cymbal crashes, aggressive drops under the voice.
  https://www.foximusic.com/blog/explainer-video-music-background/
- **Library practice**: stems let an editor rebalance a cue under narration (Audio Network); a two-frame misalignment
  makes an edit feel sloppy (Sound on Sound). Libraries most used by YouTube creators: Epidemic Sound (stems), Artlist,
  Musicbed (cinematic, editorial; higher price).
- **AI generation with structure control (2026)**: ElevenLabs Eleven Music: text prompt or a *composition plan* of up
  to 30 sections (3 s–2 min each, total ≤ 10 min) with per-section positive/negative styles (genre, mood, instruments,
  BPM, key); inpainting to regenerate or extend a section while keeping the rest; audio reference; no stems; MP3 44.1 kHz,
  lossless WAV on Pro and above; API on paid plans. Music Terms (09 Oct 2026): paid self-serve plans allow online
  commercial use including synchronisation to audiovisual content, except film, TV, radio and studio games; prompts may
  not name artists or songs. Stable Audio 2.5 (Stability AI): trained on licensed data, tracks up to 3 min, inpainting,
  via fal/Replicate; enterprise licence above $1 M revenue. Suno: high quality but no public API; Udio/Suno need legal
  review for commercial use.

### Search for existing tools (r11b, the user asked: a skill, plugin or strong repo, Reddit; no AI generation yet)
- **No plugin or skill scores documentaries.** The plugin catalogue has nothing for it. The installed `animation-studio`
  skill synthesises music in JavaScript (genre packs: lofi, boombap, orchestral, edm ...) for 15–60 s animated shorts:
  the same build-every-note approach that failed three rounds here.
- **Code-only composition repos** (algorhythm, isobar, music21, pycomposer) are hobby or research tools; none targets
  professional underscore.
- **The editing problem is solved in research code: music retargeting.** Fit a finished track to a length and make its
  change points land on given times by splicing at beats: radiotool (`retarget_to_length` with change points; Python 2
  era, does not install), reamix.me (MIT, REAPER extension, beta), Wenner et al. 2013 "Scalable Music", arXiv 2305.07347
  (hierarchical rearrangement, open code). Reimplementable with librosa (beats, bars, self-similarity jumps).
- **Professionally produced free material**: Scott Buckley's cinematic library is CC BY 4.0 (credit line required;
  covers YouTube; adaptation allowed); YouTube Audio Library and Pixabay Music are the most recommended free sources in
  Reddit summaries (Pixabay refused automated access, 403); royalty-free loop packs (Splice, SampleRadar) need a per-pack
  licence check. GitHub web pages answer 403 from the container; `git clone` works.

### What this means for our approach
1. Premium comes from professionally produced music plus craft in spotting and editing. Synthesising every note
   ourselves (3 sketches) could not reach it.
2. Spot with Harris's map: thinking music (rhythmic, neutral, beats) under information; feeling music only where earned
   (Ma-Indar: Al Haouz, the verdict); alternate; a coherent family of 3–5 tracks per video, changing at chapter turns.
3. Mix: try 20–25 dB under the voice (we used 16); no constant drone; keep air; clear 250–500 Hz and 1.5–3.5 kHz.
4. Keep in code: the spotting map from the script, editing the music to the voice (bars, swells landing on climaxes,
   extending or shortening sections), transitions and sound design, ducking and mix, the session package.

## Sketch 4 (round 12): a real composer's tracks, fitted to the story by code
The user agreed to try existing professionally produced tracks before AI generation ("ok, lets hear").
- **Music**: Scott Buckley (CC BY 4.0, credit lines in `plan_r4_tracks.json` → `tracks`, they go in the video
  description). Library kept outside git: `~/.cache/pacer/libs/buckley/` (16 tracks downloaded from the track pages,
  licence checked on each page).
- **Map (Harris's thinking/feeling)**: hook = Katabasis II (rhythmic low strings, tension) · backstory = Incredulity
  (quiet piano and synth) · Al Haouz = Echoes (solo cello, the one *feeling* moment before the verdict) · planning, plan
  and minister = Convergence (strings, synth, 4/4 pulse, building) · evidence → verdict = Uprising (slow-burn build) ·
  scene 3 = Katabasis II again (the war question returns).
- **Editing by code** (`pacer/score/retarget.py`, CLI `python -m pacer tracks <p> --ver v9 --plan
  score/plan_r4_tracks.json --name sk4`): start offsets (the hook's is searched so its strongest accent lands on room 1);
  one beat-aligned splice in Uprising chosen by chroma+MFCC similarity (0.89) so its final arrival lands on room 2
  (130.54 s vs 130.74 target); crossfades in pauses; no stretching or re-pitching. Log with every source range:
  `renders/score/sk4.log.json` (the editor can re-cut from it).
- **Mix**: a fader rider keeps the music 21 ± 3 dB under the voice while it speaks and lets it rise between lines;
  dips of 3 dB under the three key questions; pocket −3 dB at 2.5 kHz. Measured: music 20.3 dB under the voice (median),
  17–21 dB in most sections, 11–13 dB in the dots/verdict build; present 100 % of the excerpt; no clicks; −14.1 LUFS.

Result (r12): "try something else, other than this orchestra stuff, it feels too classic for me".

## Sketch 5 (round 13): modern beats and electronic ambient, same retargeting
- Tracks (Internet Archive, CC BY 3.0, licence read from each item's metadata; library `~/.cache/pacer/libs/cc_electronic/`
  with `index.json`): Broke For Free *Knock Knock* (hook and scene 3: dark hip-hop beat, D minor, 86 BPM) and *Only
  Knows* (planning: beat, G minor) · Chris Zabriskie *Direct To Video* (backstory: ambient electronic, C minor) · Kai
  Engel *Scenery* (Al Haouz: dark ambient) and *Run* (evidence → verdict: dark electronic build, splice lands its arrival
  0.1 s from room 2). Chosen by measured key (minor), tempo, percussiveness and energy curve.
- Retarget improvements: the accent search skips offsets whose span holds a near-silent gap (the first try put a 0.5 s
  break of the beat right before room 1, −61 dBFS: a drop-out, which r10 forbids); the fader rider may boost up to 12 dB.
- Measured: music 20.3 dB under the voice, present throughout (two short quiet moments at −45/−47 dBFS); −14.1 LUFS.
  Three transients flagged by the click detector at 0.21, 2.86, 14.11 s are drum hits of the track itself (the hook is a
  straight copy of the source there, no edit near them).
- Candidate pool also downloaded (CC BY): Broke For Free *Layers* and *Directionless*, Zabriskie *Direct To Video*, Kai
  Engel *The Run* (32 tracks). Many free artists' catalogues are CC BY-NC (Lee Rosevere, most Kai Engel): not usable on
  a monetised channel.

Result (r13): one note, on the hook only (0:00–0:17.6): "the music here is too distracting". Knock Knock measured the
busiest in the score: 5.3 onsets/s and 3.4 % of its energy above 2 kHz (the voice's presence range).
→ **Rule (provisional): under narration prefer sparse tracks: few transients (≈ 2 per second), little energy above
2 kHz; busy beats only where the voice rests.**

## Sketch 6 (round 14): calmer hook, blind A/B
Hook and scene 3 replaced; everything after 0:17 as sketch 5. A = Kai Engel *Tumult* (7.6 onsets/s, no highs), B =
Chris Zabriskie *What Does Anybody Know About Anything* (2.1 onsets/s, no highs). Key in `rounds/round14_key.json`.

## Outcome (r14): score handed to the editing phase
The user stopped the score step here: stock tracks are hard to adjust when the picture dictates; their editing agent
will compose score, atmospheres and SFX against the picture. Delivered: voice-only session v9 with `music/BRIEF.md`
(`pacer/templates/music_brief.md`: rejected directions verbatim, thinking/feeling spotting map for all 10 scenes, mix
numbers). Everything built here stays usable if scoring returns: `pacer/score/` (cues, sampler, synths, design,
retarget), libraries in `~/.cache/pacer/libs`.

## Open questions for the user
- Reference moments (videos + timestamps) from the named channels, to calibrate density, drop-outs and transitions.
- Which production direction (round 10, blind). Is the music share (66 %) right? Which transitions work?
- Do the music rooms work? Do the "draggy" beats still drag with music? (Not answerable on sketch 1.)
