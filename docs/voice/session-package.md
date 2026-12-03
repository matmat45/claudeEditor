# The voice session package (voice stage → picture stage)

The picture stage (this repo, any agent working in it) builds the video with code and the user's direction. It must be able to change anything, so the
deliverable is a **project**, not a mixdown: "the raw final results that is not rendered where the editor can work with
and adjust anything and finetune when the editing requires it ... files for scores, sounds ... the code, the pauses and
cuts".

## Principles
- **Non-destructive**: the original take plus decisions as data. Any decision can be changed and re-rendered.
- **Deterministic**: same inputs → same audio (verified; PSOLA seeded).
- **Previews ship too**: rendered stems/mixes in Drive for listening and quick placement, always regenerable.
- **One timeline**: everything in `timeline/` is on the output (paced) timeline, seconds, 48 kHz previews;
  `timemap.json` converts to/from the source take.
- **Explain the why**: decisions carry their reasons so the editor can judge before changing them.

## Format `pacer-session/1` (`python -m pacer session <p> --ver vN`)
```
session/
  session.json          manifest: project, version, duration, sources (Drive ids), previews, re-render commands, file guide
  README.md             instructions for the editing agent (pacer/templates/session_README.md)
  voice/edits.json      pacing decisions (gap targets, exact inserts, cuts, stretches) with where/why
  voice/render_log.json per-edit log + copy map
  voice/clean_zones.json, voice/declick.json   cleaning record
  voice/chain.json      voice chain parameters
  timeline/words.json   every word: block, scene, punctuation, src [s,e], out [s,e], alignment score
  timeline/markers.json scenes, blocks (+ TTS direction), sentences, pauses (role: scene_break / block_break / sentence /
                        comma / phrase), decisions, music_room (scene breaks held for the score)
  timeline/timemap.json copy spans: out = out_start + (src − src_start)
  music/                step 2: cue sheet, score source (code), MIDI, stem previews  (planned)
  sfx/                  library sound references with licences and placements  (planned)
```

## Without a score (Ma-Indar v9)
In the two-repo days the score was left to a separate editing agent, so the package carried `music/BRIEF.md`: the
spotting map, the user's rejected directions and the mix numbers. Ma-Indar's v9 session keeps it. Retired 2026-12-02:
in one repo the sound stage reads `docs/sound/` and the channel bible, and its brief template held Ma-Indar's own
scenes (lesson 51). Package zip + voice preview in Drive `session_vN/`.

## Score data (sketches 1–6, Ma-Indar)
The score engine and its plans were left in the re-pacer repo, which the user chose to delete (2026-12-03); what they
taught is in `docs/sound/score-attempts-2026.md`. Sound is now designed with the picture (`docs/workflow.md` stage 3),
and its data will join the picture's edit timeline rather than this package.

## Planned for the score
- `music/cues.json`: cue list on the output timeline (start, end, role: underscore / swell / sting / tail, intensity,
  sync points it respects), tempo map.
- `music/src/`: the code that synthesises each cue (deterministic, seeded), instrument/patch definitions.
- `music/midi/`: MIDI per cue/instrument for editing in other tools.
- `music/stems/` (Drive): rendered stems per cue and per layer, plus a reference mix with the voice.
- `mix.json`: levels, ducking rules (voice sidechain), master loudness target.
- `sfx/library.json`: references to library sounds (source, licence, file, placement), never baked in.
