# Scoring in code (from Ma-Indar video round 4, 2026-12-02)

The user, after the stock-track draft (round 4): "about the stock music you chose, it does not go well, together and
with the video, it does not offer freedom for a true contextual premium experience. it feels off and abrubt". Asked
which way to score: "you try composing yourself with code, research for approach that can help you or engineer new one,
high quality samples if needed you can find in the web and use ... without ai generation music for now ... a premium way
must exist ... trust in yourself".

## Why the 2026 synth sketches failed and what is different now (`docs/sound/score-attempts-2026.md`)
- Then: beds and drones laid over the voice, synthesised timbres, a score composed without a picture to look at.
- Now: **composed to the picture**. Sections with their own tempo and metre placed on the cut list, so cuts land on
  downbeats; one motif developed through the story; every drop carried by a tail, a pedal or an impact (round 4: "the
  sudden silence feels weird ... it does not hit the emotion"); **recorded instruments** only for the music (VSCO 2 CE
  strings, CC0; piano: the Salamander Grand, CC BY 3.0, the default of `score/ma_indar_r7.py`; VSCO's upright with
  `--piano upright`); a designed sub only under impacts.
- Mix by bus (strings, piano, low): EQ, a hall and a room, a pocket for the narrator (−2 to −3 dB around 2–3 kHz), glue
  compression, limiter. In the picture mix the score sits on its own bus with a gentle duck under the voice.

## Where it runs
The sample libraries are large: VSCO 2 CE is a partial checkout of about 4.5 GB, Salamander about 1.9 GB.
- **Any persistent machine** (the user's computer with Antigravity, the Studio): install them once with
  `python -m score.libs`, check them with `python -m score.libs --check`, then render locally:
  `python3 -m score.<cue> OUT_DIR`.
- **A Claude cloud session**: its network blocks those hosts, so the score renders on the user's Studio, where the
  libraries are installed (`~/work/score/libs`). Copy the repo's `score/` package there with the bridge
  (`bridge.put`), run `SCORE_LIBS=~/work/score/libs python3 -m score.<cue> OUT_DIR`, and fetch the result
  (`bridge.get`). It renders in about 16 s.
- **Output**: `score.wav` (the picture's length), `stem_*.wav`, `notes.json` (every note played).

## A score round (lesson 61)
Compose with craft in one pass: brief, cue, render (seconds), objective checks only (no clipping, loudness on target,
the voice pocket, nothing past the picture), publish. No model listening passes and no analysis scripts chasing what
something sounds like: the user's ears are the verdict, and their notes tune the next round.

## Spotting (before the cue's brief; lesson 62)
First a story spotting sheet, with the picture: for each scene, what we see, what the narrator says, what the viewer
should feel, and what the music does (enters, holds, lifts, turns, steps back). The cue is written from it. Then mark
each scene as thinking or feeling music (the channel bible's sound rules), and lift in the voice session's music
rooms (`markers.json → music_room`: scene breaks left 2.5–4 s long for the score). Ma-Indar's map, made before the
picture existed: `projects/ma-indar/session/music/BRIEF.md`.

## Palette and the channel bible (read before writing a cue)
The Tarik Dante bible keeps the verdicts on strings and piano: "too classic for me" (r12, a cinematic orchestra) and
"too classic ... a bit off" (video r7, a small close palette). Both are about overall quality, not a
genre: round 10 re-voiced r7 in processed timbres and was worse ("not contextual at all, it didnt match the story, the
visuals vibe"), and round 11's rework of r7 was "recycled". Round 12's investigative pulse (a plucked clock) was "annoying, and does not feel premium". Tarik Dante's direction is
now the user's pick, **atmospheric and cinematic** (round 13, `score/ma_indar_r13.py`): bowed vibraphone, bowed psaltery
and wine glasses for the air, low strings very soft as the floor (never the melody), a close quiet piano, deep hits and
reversed swells; a beat only in build-ups. Each cue's
brief (`AGENTS.md` rule 8) names its palette per scene and why it serves that scene.

## Files
- `score/engine.py`: `Tempo` (sections → bars, bpm per section), `Score.note/chord/sub`, `render` (buses, reverb, EQ,
  voice pocket, limiter).
- `score/sampler.py`, `score/dsp.py`: the SFZ sample player and DSP, carried over from the retired re-pacer engine.
- `score/ma_indar_r7.py`: the opening minute's cue as delivered in round 5.
- `score/ma_indar_r11.py`: r7 re-spotted to the story (round 11, rejected as recycled).
- `score/ma_indar_r12.py`: the investigative pulse (round 12, rejected: "annoying").
- `score/ma_indar_r13.py`: atmospheric (round 13); its docstring holds the story sheet, the model for every cue.
  `sampler.folder`: VCSL's folders of named one-shots (pitched by note name, round robins); `held()` in the cue chains
  a recorded sustain past its length.
- `score/ma_indar_full.py`: the whole video (round 16): r13's minute as written, then the story sheet for 1:22–11:21;
  rendered once on the Studio, sliced per part and mixed with `--reuse-picture` (`projects/ma-indar/picture/r16_*.json`).
- `score/modern.py`, `score/ma_indar_r10.py`: processing tools (grain freeze, reversed blooms, tape wobble) and the
  rejected round 10 cue; tools for a scene that calls for them, not a palette.
- `score/fader.py`: rides a score to a reference's section contour and loudness (fair blind tests).

## Credits (video description)
VSCO 2 Community Edition by Versilian Studios (Sam Gossner) and Ivy Audio (Simon Dalzell), CC0 (credit requested).
Salamander Grand Piano by Alexander Holm, CC BY 3.0 (when used).
Versilian Community Sample Library (VCSL) by Versilian Studios (Sam Gossner), CC0 (when used).

## History
Records of what was tried. Not instructions.

### The modern palette (round 10, rejected; `score/modern.py`, cue `score/ma_indar_r10.py`)
Made from the same recordings, processed, never synthesised:
- **felt piano**: the softest Salamander layers, a slow hammer (12 ms), dark (ladder low-pass ~2 kHz), a little
  saturation and tape wobble (5 cents);
- **frozen piano**: a note's decay held as a pad by long even grains (`cloud(..., norm=True)`);
- **muted pulses** (piano or marimba) with echoes on the section's own tempo, and processed percussion (log drums, a
  bass drum pitched down);
- **metal**: a bowed cymbal, a gong and a gong scrape pitched down, for air and for an impact's ring;
- **reversed blooms** of a chord into the turns.
What failed on the way: string sustains as grain clouds read as synth strings, and three streams 6 cents apart beat
at ~1.5 Hz (chorus phasing); pads under every section made a 43 s wall. Now: harmony on the felt piano left to ring; held sound only where feeling is earned.
Before a blind test both palettes are levelled to one contour (`python -m score.fader IN SECTIONS REF OUT --trim`).
