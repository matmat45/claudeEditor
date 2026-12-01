# References: what the user admires, measured

The user brings examples of what they like ("me adding examples i saw other creators doing that I liked") for every
domain: pacing ("transcripts from videos I like their pacing"), picture, scoring, sound design, and in any form: "can
be a video or even code or pictures", often found while browsing social media. The user's only job is to hand it over
(a link in chat, or the file dropped in the Drive inbox, `Studio/inbox/`) with a line on what they like; the agent
analyses, measures, files and learns from it. A reference is evidence,
like a rating: it changes rules only through `docs/learning-loop.md`, provisional until a second one agrees.
Skill: `add-reference`.

```
references/
  pacing/<yyyy-mm-dd>_<slug>.md     a timed transcript or a video whose pacing the user likes
  picture/<yyyy-mm-dd>_<slug>.md    an edit, a shot, a motion-graphics move, a look, a title sequence
  sound/<yyyy-mm-dd>_<slug>.md      a score, sound design, an atmosphere, a mix
  code/<yyyy-mm-dd>_<slug>.md       a snippet, repo, shader, Remotion/After Effects technique, a tool
```
Pictures (stills, posters, thumbnails, screenshots of a look) go under `picture/`.

## Getting the material
- Links to public pages: screenshots with `python -m editor shot`; text and code read directly.
- Social platforms (Instagram, TikTok, X, Facebook) usually block automated downloads or need a login: ask the user to
  drop the file (or a screen recording) in `Studio/inbox/`, never to fight the site. YouTube: ask for the file or the
  timestamps of interest rather than scraping.
- The file is moved from the inbox to `Studio/references/` and logged here; the inbox stays empty.
A reference about several domains goes in the first one that matters and links the others.

## Entry format
```
# <creator> — <title>
- source: <link>  (+ Drive path of any downloaded copy)   channel(s): <which of our channels it informs, or all>
- given: <date>, by the user, while working on <project or none>
- the user's words: "<verbatim: what they like>"
- moments: <timestamps the user pointed at, and what happens there>
- measured: <numbers, by kind (below)>
- frames: <Drive ids or .cache paths of key frames / screenshots>
- learned: <rules confirmed, changed or proposed, with links (docs/…, channels/…/bible.md, library/…)>
- library: <recipes extracted from it, as catalog ids (status trial)>
```

## What to measure
- **Pacing** (from a timed transcript or the audio): words per minute; pause length distribution by role (comma,
  sentence, paragraph, scene turn); longest pauses and what precedes them; hook length; how often the narration stops
  for music or a sound moment.
- **Picture** (from the video at 480p is enough): shot length distribution and cuts per minute per section; share of
  archive / stock / graphics / text / talking footage; how cuts sit against words (on the word, before, after);
  camera moves on stills; text on screen per minute; transitions used; colour and grade.
- **Sound**: music on/off share, sections per minute and where they change, thinking vs feeling, SFX per minute at turns,
  music level under the voice, loudness.

Media stays in the user's Drive or the local cache, never in git. Named so far, before any reference was filed: James
Jani, Johnny Harris, Sam Ellis ("channels that offer good sound candy").
