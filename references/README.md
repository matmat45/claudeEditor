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
- **YouTube**: Antigravity gets it (the user, 2026-12-01: "for some reason antigravity can do the job and does not get
  blocked, utilize it to research and get what needed, leave youtube and any tedious work for it"). In a Claude cloud
  session, use `agy` on the Studio (`editor/agy_research.py`, `allow: ["command(yt-dlp)"]`); when the agent *is*
  Antigravity, download directly. Fetch only the segment that matters, at its native frame rate. Never work around a
  platform's bot check.
- Social platforms (Instagram, TikTok, X, Facebook) usually block automated downloads or need a login: ask the user to
  drop the file (or a screen recording) in `Studio/inbox/`, never to fight the site.
- The file is moved from the inbox to `Studio/references/` and logged here; the inbox stays empty.
A reference about several domains goes in the first one that matters and links the others.

**Reference or drill?** A reference is studied and measured: pacing, overall style, a channel's taste. A specific
*technique* the user wants us to be able to do (a transition, an effect, an animation style, a sound move, a track's
production) becomes a **practice drill**: studied by imitating it until our version matches, then filed as a technique
card (`practice/README.md`, skill `practice`). One item can be both: filed here, drilled there.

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

Media stays in the user's Drive or the local cache, never in git. Named before the first references were filed (set 1, 2026-12-01, is in `picture/`): James
Jani, Johnny Harris, Sam Ellis ("channels that offer good sound candy").
