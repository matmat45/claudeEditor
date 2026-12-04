# Your guide to the studio brain

This guide is for you: setup, everyday work, what to expect, and why you can trust it. Whenever something you see
changes, or you ask how something works, the answer goes here; checks and the deep review keep it true.

---

## 1. What it is, in one minute

The brain is one place (this repo, kept on GitHub, with your media in Google Drive) that holds everything for your
channels:
- the voice work, the picture, the sound and the scores;
- every lesson from your notes;
- every reference you liked;
- every technique and tool that worked.

It works the same with **Claude Code** or **Antigravity**: the knowledge lives in the repo, not in an AI's memory.

| You bring | The brain does everything else |
|---|---|
| scripts and voice takes | organising Drive, files and GitHub |
| your taste: notes on the review pages, vague is fine | research, footage, archives, licences |
| references and things you like | building the picture, composing the score, the mix |
| decisions when there is a real fork | learning from every note so the next pass lands closer |
| a sign-in now and then | checking its own work before you see it |

You never need to touch GitHub, code or the repo's folders: the brain saves everything itself, at every step.
Two things are called Studio: your **Lightning Studio**, a computer in the cloud that works for the brain, and the
**Studio folder** in your Google Drive, where your media lives.

### Why each part exists
Most parts came from your ideas. Each answers a need of the work, and studios keep the same (their names in brackets):

| part | what it's for |
|---|---|
| **Review desks** | you judge by watching and listening; nothing you'd see or hear changes without a round (dailies) |
| **Inbox and scout** | one place to hand over anything; the scout sends only the moments you marked (ingest) |
| **References** | what you admire elsewhere, measured, so the brain learns your taste (a reference reel) |
| **Channel style guide** | your taste as rules that every video on the channel follows (a show bible) |
| **Library** | what worked, ready to reuse, with its licence, including skills and tools borrowed from other makers (an asset library) |
| **Practice drills** | a technique learned by imitation before it goes into a video (R&D) |
| **Looks** | a whole look you loved, kept to be inspired by when you ask (a look book) |
| **Lessons, improvement list** | no mistake twice; faster methods, measured (post-mortems, pipeline work) |
| **Checks, deep review** | the brain stays true and tidy as it grows (QC) |

Parts you haven't needed yet (looks, practice drills) cost nothing until you ask; if one hasn't earned its place after
a few videos, the deep review asks you about it. New ideas fit into these parts first; a new part has to earn its place.

---

## 2. The first time on a new machine or agent: one setup conversation

Open a **new chat** with the repo and say:

> **set up everything**

In Claude Code you can also type `/setup`. In Antigravity, open the repo folder and say the same words.

What happens:
1. It installs everything it can by itself, which takes a few minutes.
2. It shows a short checklist: what is **ready**, what is **needed now**, what is **needed for some steps**, and what
   is **optional**.
3. It walks you through each sign-in, **one at a time**, saying why it matters:
   - **Google Drive**: your takes, references and deliveries.
   - **Google Colab**: the GPU builds.
   - **Lightning**: your Lightning Studio. Claude in the cloud uses it for downloads, scores and the scout.
   - **GitHub**: only in Antigravity, so it can save the brain.
   - **API keys** for stock and sound libraries: optional, and only if you want them now.
4. For each sign-in you open a link, approve, and paste back a **one-time code**: the only thing you ever paste into
   the chat. Keys go into a secure form (Claude) or a private settings file (Antigravity), never into the chat.
5. It checks everything again and ends with **"You're ready"**.

It takes about 10 to 15 minutes the first time. Then open another chat and start working.

**How long sign-ins last.** On your own computer or the Lightning Studio, they stay. A new Claude chat starts fresh: its
**first reply** asks for every sign-in at once (Drive, Colab, Lightning; about a minute) and wakes your Studio.

You can always ask **"is everything ready?"** to see the checklist.

---

## 3. Everyday: starting a work session

Open a new chat (in Claude: the **Editor** environment, which holds your Lightning Studio's key) and say one of these:
- **"continue"**: it picks up where things stand.
- **"new project: …"** or **"new voiceover"**: put your files in the Drive **inbox** first (section 5 says which).
- **"check the desk"**: you left notes on a review page.
- **"check the inbox"**: you dropped something in Drive.

At the start it checks itself (setup and repo health) and tells you, in a few lines, where each project stands and what
it will do next. If it says a **deep review is due**, see section 7.

---

## 4. The review rounds: your main job

Everything you would see or hear goes to a **Review Desk**: a page with the video or audio where you can:
- leave a note at a moment, or drag over a section;
- **draw** on a frame (box, circle, arrow, pen, pin), even across several frames, to show a movement;
- rate shots quickly;
- pick in blind A/B tests when there is a real choice.

**Notes can be vague.** Examples from your own rounds, and what happened:

| your note | what the brain did |
|---|---|
| "this feels frantic, not seamless, the aesthetics of the map does not feel right" | turned a 3 s zoom into one slow 8.6 s move under the text, and regraded the map to the film's look |
| "the yellow text is over the white one. and the overall layout feels wrong" | rebuilt the title block, right-aligned, with a clear gap |
| "no powerpoint presentation cliches please" | removed every counter and slide; text now only says what the picture can't |
| "the sudden silence feels weird" | no dead air any more: a build, then a tail that carries the drop |

Then say **"check the desk"**. It replies under every note with what it was, what it changed and where to look, builds
the next version, and writes down what it learned, so the same note never has to be given twice.

**What to expect**:
- Previews are **960×540 drafts** built from your originals: about 2½ minutes a minute of picture (6 to 7 when the
  text changed); 1080p once you like the direction. Each round says how it was made: where it ran, from what.
- The desk **streams**: it plays within seconds, and a jump loads only that part. Before a round the brain runs one
  quick check and looks at one sheet of frames, not frame by frame: your eyes point it at what feels off.
- The first rounds of a new video or a new channel need several notes. The trend is **fewer notes per round**, because
  your taste is written into the channel's style guide.

---

## 5. Feeding the brain: references, practice, tutorials, material

**Your Studio folder in Drive.** Everything lives in Google Drive → **Studio**. Its **READ ME** explains every
folder in it. You only ever put things in the **inbox**; the brain files the rest. Each video gets a folder inside its
channel's: **input** (your take, script and transcript), **versions** (every round), **work** (the brain's) and
**final** (the finished video, ready for you to upload). Please don't delete or rename anything there: ask in chat,
and it is done cleanly. If you see something in Studio that the READ ME doesn't explain, say so: that's a slip, and it
gets fixed for good. Outside the Studio folder, keep your **rvc_project** folder: Ma-Indar's original take, script and
voice versions live there, and Studio only links to them. The old re-pacer repo on GitHub is no longer needed; GitHub
doesn't let the brain delete a repo, so that click is yours: its **Settings** → **Delete this repository**.

**Starting a new video.** Put three files in the inbox, loose or in one folder: the voice take (the WAV after RVC),
the direction script you gave Gemini, and Gemini's word-timed transcript. Then say **new project: …** with its title
(and the channel, if it isn't the one we're on). The brain makes the video's folder, moves the three files into its
**input**, and starts the voice work. To keep files where they are, paste their Drive links instead: the brain links
to them and moves nothing, so keep that folder (as with rvc_project).

**The inbox** (Google Drive → Studio → **inbox**): drop anything. A note is optional; one word helps:
- **reference**: you like the style, pacing or sound;
- **practice**: learn to do this;
- **tutorial**: learn from what they explain;
- **use**: material for a video.

Add a project name if it is for one. Then say **"check the inbox"**. You can also just paste a link in chat with a line
on what you like. The inbox is checked at the start of every session and whenever you say so, and each check empties
it: every item is moved (not copied) where it belongs, by your note or the brain's judgement, and you're told what each
became. Nothing is deleted unless you ask.

**The inbox scout** is the fast way for long videos, links (YouTube, Shorts, Facebook reels …), pictures and sounds:
1. In any chat, say **start the scout**. Within a few minutes your private link is in Drive → Studio → **Inbox scout
   link** (with Antigravity on your own computer, it gives you a local link instead).
2. Paste a link or drop a file, open it, and mark what you like: moments, sections, drawings, shot ratings.
3. Choose what it is for, then press **Send to inbox**. Only the parts you marked travel.

The link changes each time. The scout switches itself off 15 minutes after you stop using it, which lets your
Lightning Studio sleep and save credits. Without a chat open: open your Lightning Studio on lightning.ai, run
`bash ~/work/scout/link.sh` in its terminal, open the link it prints, then close its tab (an open tab keeps it awake).

**Practice mode**: when you like a technique, say for example:
> practice: the transition at 2:10 in this video — the way the map folds into the street
> here's a tutorial, learn this effect: (link)

It studies the moment frame by frame, rebuilds it as a reusable tool, and shows you the original and its version side
by side, sometimes as a blind test. Once you say it's nailed, it files the tool with notes on when to use it and when
not. Every video re-tunes these tools to its own look, so nothing ends up looking like a template or a Frankenstein.

**Ready-made skills and tools.** When a job is new to the brain (a complex animation, a 3D shot, a tool it lacks), it
first looks for one already made by the tool's own maker, Anthropic, Google, OpenAI or well-known community makers.
Some published skills are malicious, so it reads every file before anything runs, and keeps a skill only while what it
helps make passes your review; otherwise it improves it, swaps it or builds its own. To point it at one, say **learn
from this skill: (link)**, or ask **is there a ready-made skill for this?**

**The looks catalogue**: when you approve a video, or say a look is right, its whole look is saved (grade, type,
camera, pacing, sound), with stills in Drive → Studio → **looks**. It's never used on its own; every video starts
fresh from its topic. When you want it, say:
> use the *Night alert* look as inspiration

The brain keeps the feel and re-makes the palette, type, camera, pacing and score for the new topic: inspired, never
pasted. You curate it: **show me the looks**, **keep / rename / delete the … look**.

**Updating a look.** A video made from a look often ends up better than the look. When you're happy with it, say:
> update the *Night alert* look with this one

It becomes the look's next version; each keeps its stills (Drive → Studio → looks → the look → v1, v2 …), and you can
say **go back to the previous version of the … look**. From the second version on, the look's card shows its core (what
stayed the same in every video made from it: what "inspired by" keeps) and what changed with each topic. If the new
video moved far from the look's feel, the brain asks first: update the look, or keep this one as a new look?

---

## 6. Claude or Antigravity: one brain

- **Start in one, continue in the other.** The brain lives on GitHub and in your Drive.
- **One at a time on a project.** Let the current one finish saving its checkpoint; it says when it's saved.
- **Each uses its strengths:**
  - Claude uses your Lightning Studio for what its cloud machine can't do: downloads, the music libraries, and
    Antigravity's fast Hydrogen helpers for bulk work.
  - Antigravity (for example the Neon orchestrator) does those directly and hands bulk work to its own helpers.
- **Review Desks:** in Claude, pages in your Claude account; in Antigravity, the same desk, with a link it gives you.
- **One catch:** notes you left on a Claude desk that Claude hasn't read yet: paste them into Antigravity.
- **Skills and /learn:** Antigravity makes skills with its built-in guide and **/learn**, Claude with Anthropic's
  skill-creator; either way they are tested and saved in the brain, for both. You never need /learn (lessons are
  saved after every round), but if you use it, approve its proposal and the lesson lands in the brain.

---

## 7. Keeping it top-tier: the deep review

Work at your usual setting (Claude at high effort; Neon high in Antigravity). The brain carries the rigour: written
rules, a short brief before every build, and a health check at every session start.

Every few weeks, or after each finished video, the start-of-session status says **"deep review due"**. Then open a
fresh chat at the **highest reasoning level** and say:

> **deep review**

It goes through everything: checks itself, gets a second opinion from another AI family, **reads the records of
recent chats** (Claude's itself; Antigravity's from its machine, or an export you drop in the inbox), reconciles every
guide with what you said, curates the library and retires what nothing uses. Then it fixes what drifted and tells you
in plain words. No need to keep old chats for it. Any top model at its highest setting can run it.

---

## 8. What to expect, honestly

- **Is it ready? Yes.** Proven: the voice stage on a whole video, picture and score through nine rounds on Ma-Indar's
  first minute. First times still ahead (the rest of a video, 1080p, the final mix, publishing) may need fixes. When a
  chat cuts a corner anyway, say so: it is fixed, recorded and turned into a check.
- **Speed**: a minute of picture in about 2 minutes (5 when its text changed), a score in 16 s, a scout link in about a
  minute. A new tool's first run is slow (Nassif's 7 s took an hour: one-time setups, a lost job, text re-drawn); now
  heavy setups wait in your Drive (`Studio/library/tools`), text is drawn once, and many stills share one job: the
  machine's start (3-6 min, plus Colab's queue) is paid once, then ~1 min per shot.
  A round of notes on the whole 11-minute video takes about an hour today (round 17: 53 min, two thirds of it waiting
  on renders); the times it reports come from its own log. Changes that make that shorter are in `improve/backlog.json`.
- **It cannot hear and only sees still frames**, and no other model listens for it. It composes by craft; your ears
  decide. That is why the desks exist, and why blind tests are used when choices are close.
- **First passes are not final**, early in a channel especially; each round makes the next better. It learns while you
  work with it; nothing runs between chats. Long chats are summarised; the brain's files stay untouched.
- **Occasional hiccups, and what it does about them:**
  - **Google Drive sometimes slows down** (Google shares one allowance among many apps). It waits and retries. A
    5-minute setup gives the brain an allowance of its own (ask for your **own Google client** whenever you like).
  - **Lightning's plugin menu may be unavailable.** The scout's link command works around it.
  - **Colab's GPUs are often busy for a few minutes.** It asks for a T4 and an L4 side by side, again and again,
    while this machine starts the same build; whichever finishes first is used, so it never sits waiting on Colab.
- **Costs**:
  - **Colab:** a build machine stops 5 minutes after the last build.
  - **Your Lightning Studio:** it sleeps after 10 idle minutes; close its tab when done. The scout stops by itself.
  - **Drive space:** each video's versions, footage and final file grow (Ma-Indar so far about 2.7 GB of your 5 TB; a
    whole video 5 to 15 GB). Tool setups are kept only when they save time. Old drafts can be re-made if needed.

---

## 9. Why you can trust it

- **Nothing is lost:** every version is kept; your takes and footage are never modified; decisions are saved with
  their reason ("round 4: …"); any step can be undone.
- **Your accounts and privacy:**
  - no keys or passwords in chat or in the repo;
  - no emails or account names in files;
  - your Drive files are never deleted or renamed by the agent.
- **Licences:** every outside asset is recorded with its source, licence and credit. Before publishing, it goes through
  the credits and any news excerpts with you.
- **Borrowed skills and tools:** only from makers with a reputation, at one fixed version, read in full before use;
  your verdicts decide whether they stay (section 5).
- **Honesty:** it reports what was verified and how, says plainly when something failed, and writes each mistake down
  as a lesson with the rule and the check that prevent it.
- **Best tool for the result:** the best tool for the moment (its licence noted, never a veto), on Colab's GPUs; what
  worked or failed is kept in the library for every video (Nassif: SHARP's real 3D camera beat the flat 2.5D, picked blind).
- **You stay in control:** nothing you see or hear changes without a desk round. Taste calls and publishing are yours.

### How slips are caught
A slip is something left out of date or untrue: a folder added to Drive without its line in the READ ME, a guide that
misses an answer, a promise nothing keeps. Five layers catch them, each catching what the one before missed:
1. **One source, copies made from it.** The READ ME is written from the brain's own list, so it can't forget a folder.
2. **Things that must change together are named**, and checked together.
3. **Automatic checks** at the start of every session and before every change is saved.
4. **A deep review now and then**, with fresh eyes from another AI, for what no automatic check can see (section 7).
5. **The ratchet.** Every slip found, by you, the brain or a check, is fixed *and* turned into a new check.

Honestly: nothing catches every slip the moment it happens. Automatic checks see what is missing; whether what is
written is still right, the deep review reads. A slip is caught by the next session's checks or the next deep review
at the latest, and once caught, its kind is closed for good. Your eye counts too: if something looks off, say so, as
on 3 December (sign-ins put off, a 20-minute stuck job, a desk that loaded everything): each now has a check.

**GitHub checks too.** GitHub, where the brain is stored, runs the same checks on every change, whichever AI made it.
If one fails, GitHub may email you "Run failed": ignore it; the AI fixes it before anything else is merged.

### How it stays simple as it grows
New tools, pipelines, looks, drills and examples will keep arriving. Size isn't the danger; mess is. Five rules keep
the brain tidy, and each one has an automatic check:
- **Everything has one home**, listed in the brain's index: nothing is left where no one will find it.
- **One current way to do each job.** When a better way arrives, the old one is retired in the same step. It stays in
  the history, so nothing is lost, but no one can pick it by mistake.
- **What the brain must read stays short.** Each working document has a size limit; history sits below it, looked up
  only when needed.
- **Each fact is written once.** Everything else points to it, so no two copies can disagree.
- **Nothing lives only in a chat.** What you say, ask or decide is written into the brain before a change is saved.

Every change passes these checks; each deep review measures and distils the brain: it grows in ability, not clutter.

---

## 10. Your journey

1. **Day one**: the setup conversation (about 15 minutes).
2. **A new video**:
   1. Put the voice take, its script and transcript in the inbox; say **new project: …** (section 5).
   2. **Voice rounds** on the audio desk (pacing, cleaning) until you sign off.
   3. **Picture** in stretches of about a minute, a desk round each; sound and a draft score from the first draft.
   4. **1080p** once you like the direction.
   5. **The final mix and a publishing checklist** (credits, licences).
3. **Along the way**: drop references; ask for practice drills when a technique catches your eye.
4. **After the video**: a deep review, and a short look at what got faster.
5. **The next video**: fewer rounds; the style guide, library and techniques carry over.
6. **A new channel**: say so. It starts a style guide of its own from what is already proven, never from scratch.

---

## 11. Phrases that work

| say | it does |
|---|---|
| **set up everything** | the setup conversation (new machine or agent) |
| **is everything ready?** | shows the setup checklist |
| **continue** | picks up where things stand |
| **new project: …** / **new voiceover** | makes the video's folder, files what you put in the inbox, starts the voice |
| **check the desk** | reads your notes, replies, builds the next version |
| **check the inbox** | files and learns from what you dropped |
| **practice: (link or file) — what you like** | a practice drill |
| **here's a tutorial: (link)** | learns from the explanation, then practices it |
| **save this look** / **use the … look as inspiration** / **show me the looks** | the looks catalogue |
| **update the … look with this one** / **go back to the previous version of the … look** | a look's versions |
| **keep / rename / delete the … look** | curating the catalogue |
| **deep review** | the top-to-bottom check, at the highest reasoning level |
| **start the scout** | starts the inbox scout on your Lightning Studio; its link lands in Drive (Studio → Inbox scout link) |
| **is there a ready-made skill for this?** | looks for one others already made, reads it, tries it on the task (section 5) |
| **learn from this skill: (link)** | reads it, then takes the skill, or the part we need, into the brain |
| **something feels off about …** | investigates, explains, fixes the cause |

## 12. If something goes wrong

Say what you see in plain words; a screenshot helps. It investigates, tells you what happened, fixes the cause, and
writes it down so it doesn't happen again. Common cases:
- **Your Lightning Studio is asleep**: it wakes it (about 3 minutes).
- **The scout link no longer works**: it closed after 15 unused minutes. Say **start the scout** again.
- **A review page won't load**: reload it, and say so if it persists.
- **Drive is slow**: it waits and retries by itself.
- **Something is out of date** (the READ ME, this guide, an answer you were given): say so. It is fixed, with a check.
