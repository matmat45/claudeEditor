# Looks: a catalogue of looks we made, to be inspired by on request

The user (2026-12-02): "what if we arrived at a specific look/aesthetics, for a project ... a curated catalogue we
build and evolve, for each channel/genre ... the brain works normally for any project without it, unless I prompt it
to get inspired by a vibe we made, 'inspired' not copy paste, since each project commands its own palette and pacing.
and also can delete what I dont like anymore."

**How it differs from what we already have:**

| | what it holds | used |
|---|---|---|
| `references/` | other creators' work, measured | to learn taste |
| `library/` | single techniques, tools and pipelines | in any video, by function |
| the channel bible | the channel's identity (its type, its don'ts) | always, for that channel |
| **`looks/`** | **a whole look of ours that the user approved**: grade and finish, type, camera language, pacing, sound palette, with stills | **only when the user asks**, as a starting point |

## The rules
1. **Captured from approved work only.** When the user signs off a video, or says a look is right, the agent saves it
   as a `candidate` and tells them in one line ("saved this video's look as *Night alert*"). Nothing rejected becomes
   a look.
2. **Never used by default.** Every project starts fresh from its topic. A look comes in only when the user asks:
   "use the *Night alert* look as inspiration".
3. **Inspired, not pasted.** The brief (`AGENTS.md` rule 8) splits the look in two:
   - **The feel, kept:** the grade's character, the restraint, the camera's calm, how sound sits under the voice.
   - **Re-derived for the new topic:** the palette from the new subject's world, the type scale for its text, the
     camera moves for its beats, the pacing for its script, the score for its emotions.

   Same family, never a template (`library/README.md` → anti-template rule).
4. **The user curates it.** "keep the *X* look", "rename it", "delete the *X* look" (removes the entry; its Drive
   folder goes to the trash). Looks nobody used for a long time are offered for deletion in a deep review, never
   deleted silently.
5. **Looks get better.** Each time a look inspires a new video that the user approves, its card gains a version: what
   changed and why. Over time the catalogue holds fewer, better looks.

## What a look holds
`looks/<slug>/look.json` (made by `python -m editor.looks capture`):
- the source (project, round, the spec file, the commit);
- picture:
  - finish presets and overrides;
  - a palette measured from the frames, with brightness, contrast and saturation;
  - type: fonts, sizes, alignment, shadow and scrim;
  - camera moves: zoom ranges and durations;
  - transitions;
- pacing: shot lengths and cuts per minute;
- sound: score, beds and effects, and how much they duck;
- the user's words.

`look.md` is the plain-words card: the mood, what defines the feel, when it fits, when not, and how to be inspired by
it.

Stills and a contact sheet go to Drive, `Studio/looks/<slug>/`, so the user can browse the catalogue visually; media
never goes into git.

## Phrases
- **save this look** (or "…as *name*"): captures the current or last approved video's look;
- **show me the looks**: the list, with links to the stills;
- **use the *name* look as inspiration**: as rule 3;
- **keep / rename / delete the *name* look**.
