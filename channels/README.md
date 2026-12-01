# Channels

Each YouTube channel commands its own taste ("each channel might command different taste and style bible", the user,
2026-12-01). A channel folder holds its **style bible**; projects point to it (`project.json → channel`). The user says
when a new channel starts; until then projects use `_default/`.

```
channels/<slug>/
  bible.md        the style bible (format below), every rule with its evidence
  README.md       the channel: name, audience, language, link, projects (newest first)
```

## Style bible format (`bible.md`)
1. **Identity**: topic territory, audience, language and dialect, promise of the channel, tone.
2. **Voice and pacing**: TTS voice / RVC model, words per minute, pause values that differ from `docs/voice/pacing.md`.
3. **Picture language**: source mix (archive / stock / code-made / AI), shot length range, cut rhythm against the voice,
   camera moves, colour and grade, type (fonts, sizes, where text appears), maps and diagrams, transitions.
4. **Sound**: music families (thinking / feeling), density under the voice, SFX density and style ("sound candy"),
   atmospheres, mix numbers.
5. **Structure**: hook length, chapter cards, recurring segments, end.
6. **References** that define the channel (links to `references/`).
7. **Don'ts**: rejected directions, with the user's words.
8. **Evidence log**: what changed in this bible, when, and why (project, round, quote).

Precedence: the user's words in the current round → the channel bible → global docs (`docs/`) → defaults.
