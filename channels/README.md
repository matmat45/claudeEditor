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

## Inheritance: a new channel starts from what is already proven
The user (2026-12-01): channels have different styles and genres but "might share specific stuff ... look, aesthetics,
creativity", and a second channel should not "start from scratch, cause we would have already built solid workflow,
aesthetics experience". Knowledge sits in three layers:
1. **Studio-wide craft** (`docs/`, the workflow, the tools, the voice treatment, lessons): every channel gets it
   automatically. It is about doing things well, not about a look.
2. **Shared style** (library entries and bible rules that can travel): looks, motion habits, type systems, transitions,
   sound families, pacing values. Each carries where it was proven (`library/catalog.json → evidence, used_in`).
3. **Channel identity** (`channels/<c>/bible.md`): what makes this channel itself; it never leaks into another channel
   unless the user wants it to.

A bible starts with an **inherits** line: `inherits: <channel> (look, pacing) · <channel> (sound) · studio craft`, then
lists only its own decisions and its overrides. Precedence inside a bible: its own rules → what it inherits → studio.

**New channel kickoff** (the user says "new channel"):
1. Ask three things: the genre and audience, one or two references, how close it should feel to an existing channel.
2. Draft `bible.md` v0: inherit what fits from proven entries and other bibles, mark everything not yet proven for this
   channel as provisional, and list what must be different, so the channels do not look alike (templating is judged
   across a creator's channels too).
3. Show it as a short visual test on the desk (a few style frames and a 20 s sequence), not a document. The user reacts;
   the bible updates.
4. The first video starts from that bible. A rule that proves itself on a second channel moves up a layer (bible →
   shared style → studio craft); a rule that fails on one channel gets marked "not for <channel>", not deleted.
