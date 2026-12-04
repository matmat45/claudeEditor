# Looks: a catalogue of whole looks, ours or learned, to start a video from on request

The user (2026-12-02): "what if we arrived at a specific look/aesthetics, for a project ... a curated catalogue we
build and evolve, for each channel/genre ... the brain works normally for any project without it, unless I prompt it
to get inspired by a vibe we made, 'inspired' not copy paste, since each project commands its own palette and pacing.
and also can delete what I dont like anymore." And (2026-12-04): "the reason is to save a result I made and liked, or
even replicating and reverse engineering an entire look from a video I like to save as look. Which have aesthetics,
pacing, choreography, sound design ... and can be useful in one shot-ing and adapting it to a topic when I give my
audio, transcript, research ... and select a saved one."

**How it differs from what we already have:**

| | what it holds | used |
|---|---|---|
| `references/` | other creators' work, measured | to learn taste |
| `library/` | single techniques, tools and pipelines | in any video, by function |
| the channel bible | the channel's character and what its rounds taught (its don'ts) | always, for that channel |
| **`looks/`** | **a whole look**, ours (a result the user liked) or learned from someone else's video: world, palette and light, type, camera and motion, moves, pacing, choreography, sound | **only when the user asks**, as a video's starting direction |

## The rules
1. **Two ways in.**
   - **Ours**: when the user signs off a video, or says a look is right, the agent saves it as a `candidate` and tells
     them in one line ("saved this video's look as *Night alert*"). Nothing rejected becomes a look.
   - **Learned from someone else's video** (the scout's *Whole look*, or "learn this whole look"): `python -m editor.looks
     study "Name" --source <link>`. The agent studies it like a drill at the scale of a whole look (`practice/README.md`):
     frames, curves and sound measured; `look.md` filled in numbers in the terms of a video direction; a drill queued
     for each signature technique; a 15-20 s **proof** built on our own material and shown on the practice desk. On the
     user's yes it is `keep`. Only the method is ours: none of the source's footage, art, music or type enters a video.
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
5. **Looks get better, on the user's word.** A video made from a look often ends better than the look it started from.
   When the user approves it and asks to carry it into the look ("update the *X* look with this one"), the agent
   saves it as the look's next **version** (`python -m editor.looks update`): what changed, measured, and the user's
   why. Nothing is lost: every version keeps its stills, and "go back to the previous version" restores it as a new
   version.
   - **The core.** From two videos on, the card separates what stayed the same in every video made from the look
     (for example the contrast, the restraint in text, the calm of the camera) from what varied with the topic (the
     palette, the pacing). The core is what "inspired by" keeps; the rest is re-derived. So each version sharpens what
     the look really is.
   - **Update or a new look?** If the new video moved away from what every earlier version shared (the tool flags
     it), the agent asks in one line: "update *X*, or keep this as a new look?". Both are fine; the user decides.

   Over time the catalogue holds fewer, better looks.

## What a look holds
`looks/<slug>/look.json` (made by `python -m editor.looks capture`, grown by `update`): a list of **versions**, one per
approved video, and the newest mirrored on top. Each version holds:
- the source (project, the spec file, the commit) and the user's words (why it was kept or updated);
- picture:
  - finish presets and overrides;
  - a palette measured from the frames, with brightness, contrast and saturation;
  - type: fonts, sizes, alignment, shadow and scrim;
  - camera moves: zoom ranges and durations;
  - transitions;
- pacing: shot lengths and cuts per minute;
- sound: score, beds and effects, and how much they duck;
- what changed from the previous version.

`look.md` is the plain-words card: the core and what varies (from two versions on), the current version, when it
fits and when not, every version with its why, and where it was used as inspiration.

In Drive, `Studio/looks/<name>/` holds "About this look" (the same card) and one folder of stills and a contact sheet
per version (`v1`, `v2` …), so the user can browse the catalogue and its history visually; media never goes into git.

## One shot from a look
"New project: … use the *X* look" (with the take, the script, the research): the video's direction
(`docs/direction.md`) starts from the look instead of from two or three proposals; the agent re-derives what the topic
changes (palette from its world, type for its text, the camera for its beats, the pacing for its script, the score for
its feelings) and builds the **whole video as round 1**, not a minute at a time: the direction is already agreed. The
first desk round says in one line what was kept from the look and what was re-derived.

## Phrases
- **save this look** (or "…as *name*"): captures the current or last approved video's look (`capture`);
- **learn this whole look** (or the scout's *Whole look*): a look from someone else's video (`study`, then the proof, then `keep`);
- **show me the looks**: the list, with links to the stills (`list`, `show`);
- **use the *name* look**: with a new video's files, its whole first cut in that look (one shot), or as inspiration for
  a section; as rule 3 (`use`: the card, and the use is logged);
- **update the *name* look with this one**: rule 5 (`update`);
- **go back to the previous version of the *name* look**: (`history`, `revert`);
- **keep / rename / delete the *name* look** (`keep`, `rename`, `delete`).
