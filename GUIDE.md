# Your guide to the studio brain

This guide is for you, not for the agents. It explains how to set things up, how to work with the brain day to day,
what to expect, and why you can trust it. Whenever something you see changes, the agents update this guide; a deep
review checks that it is still true.

---

## 1. What it is, in one minute

The brain is one place (this repo, kept on GitHub, with your media in Google Drive) that holds everything for your
channels:
- the voice work, the picture, the sound and the scores;
- every lesson from your notes;
- every reference you liked;
- every technique and tool that worked.

It works the same with **Claude Code** or **Antigravity**, because the knowledge lives in the repo, not in any one AI's
memory.

| You bring | The brain does everything else |
|---|---|
| scripts and voice takes | organising Drive, files and GitHub |
| your taste: notes on the review pages, vague is fine | research, footage, archives, licences |
| references and things you like | building the picture, composing the score, the mix |
| decisions when there is a real fork | learning from every note so the next pass lands closer |
| a sign-in now and then | checking its own work before you see it |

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
   - **Lightning**: your Studio. Claude in the cloud uses it for downloads, scores and the scout.
   - **GitHub**: only in Antigravity, so it can save the brain.
   - **API keys** for stock and sound libraries: optional, and only if you want them now.
4. For each sign-in you open a link, approve, and paste back a **one-time code**. That is the only thing you ever paste
   into the chat. Passwords and keys never go in chat: keys go into a secure form (Claude) or a private settings file
   (Antigravity), and the agent tells you which.
5. It checks everything again and ends with **"You're ready"**.

It takes about 10 to 15 minutes the first time. Then open another chat and start working.

**How long sign-ins last.**
- **On your own computer or the Studio:** they stay.
- **In a new Claude cloud session:**
  - Colab and the Studio are restored automatically.
  - Google Drive may ask again (about a minute).
  - The agent only asks when a step needs it.

You can always ask **"is everything ready?"** to see the checklist.

---

## 3. Everyday: starting a work session

Open a new chat and say one of these:
- **"continue"**: it picks up where things stand.
- **"new project: …"** or **"new voiceover"**: you hand over the script and the take (Drive inbox or a link).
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
- Previews are **960×540 drafts**, for speed (about 3 to 6 minutes for a minute of picture). Full 1080p comes once you
  like the direction.
- The first rounds of a new video or a new channel need several notes. The trend is **fewer notes per round**, because
  your taste is written into the channel's style guide.

---

## 5. Feeding the brain: references, practice, tutorials, material

**The inbox** (Google Drive → Studio → **inbox**): drop anything. A note is optional; one word helps:
- **reference**: you like the style, pacing or sound;
- **practice**: learn to do this;
- **tutorial**: learn from what they explain;
- **use**: material for a video.

Add a project name if it is for one. Then say **"check the inbox"**. You can also just paste a link in chat with a line
on what you like.

**The inbox scout** is the fast way for long videos, links (YouTube, Shorts, Facebook reels …), pictures and sounds:
1. Open your Studio on lightning.ai (start it if it is asleep).
2. In its terminal run: `bash ~/work/scout/link.sh`.
3. Open the link it prints. A copy is also in Drive → Studio → **Inbox scout link**. Then close the Studio's tab: an open
   VS Code tab keeps the Studio awake.
4. Paste a link or drop a file, open it, and mark what you like: moments, sections, drawings, shot ratings.
5. Choose what it is for, then press **Send to inbox**. Only the parts you marked travel.

The link changes every time you run the command. The scout switches itself off 15 minutes after you stop using it,
which lets the Studio sleep and save credits.

**Practice mode**: when you like a technique, say for example:
> practice: the transition at 2:10 in this video — the way the map folds into the street
> here's a tutorial, learn this effect: (link)

It studies the moment frame by frame, rebuilds it as a reusable tool, and shows you the original and its version side
by side, sometimes as a blind test. Once you say it's nailed, it files the tool with notes on when to use it and when
not. Every video re-tunes these tools to its own look, so nothing ends up looking like a template or a Frankenstein.

**The looks catalogue**: when you approve a video, or say a look is right, its whole look is saved (grade, type,
camera, pacing, sound), with stills in Drive → Studio → **looks**. It's never used on its own; every video starts
fresh from its topic. When you want it, say:
> use the *Night alert* look as inspiration

The brain keeps the feel and re-makes the palette, type, camera, pacing and score for the new topic: inspired, never
pasted. You curate it: **show me the looks**, **keep / rename / delete the … look**.

---

## 6. Claude or Antigravity: one brain

- **Start in one, continue in the other.** The brain lives on GitHub and in your Drive.
- **One at a time on a project.** Let the current one finish saving its checkpoint; it says when it's saved.
- **Each uses its strengths:**
  - Claude uses your Studio for what its cloud machine can't do: downloads, the music libraries, and Antigravity's
    fast Hydrogen helpers for bulk work.
  - Antigravity (for example the Neon orchestrator) does those directly and hands bulk work to its own helpers.
- **Review Desks:**
  - in Claude, they are pages in your Claude account;
  - in Antigravity, the same desk runs from its machine, and it gives you the link.
- **One catch:** if you left notes on a Claude desk and switch to Antigravity before Claude read them, paste the notes
  in.

---

## 7. Keeping it top-tier: the deep review

Work at your usual setting (Claude at high effort; Neon high in Antigravity). The brain carries the rigour: written
rules, a short brief before every build, and a health check at every session start.

Every few weeks, or after each finished video, the start-of-session status says **"deep review due"**. Then open a
fresh chat at the **highest reasoning level** and say:

> **deep review**

It goes through everything:
- it checks itself;
- it gets a second opinion from another AI family;
- it reconciles every guide with what you said;
- it curates the library;
- it looks at whether work is getting faster.

Then it fixes what drifted and tells you in plain words what it found. Between reviews, normal sessions note anything
odd for the next one.

---

## 8. What to expect, honestly

- **Speed**:
  - a minute of picture builds in 3 to 6 minutes;
  - a score renders in about 16 seconds;
  - a YouTube link is ready in the scout in about a minute;
  - a sleeping Studio wakes in about 3 minutes.
- **It cannot hear and only sees still frames.** Measurements rule out bad options; your eyes and ears decide. That is
  why the desks exist, and why blind tests are used when choices are close.
- **First passes are not final**, especially early in a channel. Each round makes the next first pass better: lessons,
  style guide, library, and a list of faster methods it keeps improving.
- **Occasional hiccups, and what it does about them:**
  - **Google Drive sometimes slows down** (a shared Google quota). It waits and retries; the optional "own Google
    client" setup removes this.
  - **Lightning's plugin menu may be unavailable.** The scout's link command works around it.
  - **A GPU type may be busy.** It takes another, or waits when the wait is worth it.
- **Costs**:
  - **Colab:** a build machine stops 5 minutes after the last build.
  - **Your Studio:** it sleeps after 10 idle minutes. Close its tab when you're done; the scout switches off by itself.

---

## 9. Why you can trust it

- **Nothing is lost:**
  - every version is kept;
  - your takes and footage are never modified;
  - decisions are saved as files with the reason ("round 4: …");
  - any step can be undone.
- **Your accounts and privacy:**
  - no keys or passwords in chat or in the repo;
  - no emails or account names in files;
  - your Drive files are never deleted or renamed by the agent.
- **Licences:** every outside asset is recorded with its source, licence and credit. Before publishing, it goes through
  the credits and any news excerpts with you.
- **Honesty:** it reports what was verified and how, says plainly when something failed, and writes each mistake down
  as a lesson with the rule that prevents it. For example, after a tool kept your Studio awake for an hour, it found why,
  fixed it, and added the check.
- **You stay in control:** nothing changes what you see or hear without a desk round. Taste calls are yours.
  Publishing is yours.

---

## 10. Your journey

1. **Day one**: the setup conversation (about 15 minutes).
2. **A new video**:
   1. Hand over the script and the voice take.
   2. **Voice rounds** on the audio desk (pacing, cleaning) until you sign off.
   3. **Picture** in stretches of about a minute, a desk round each. Sound and a draft score come from the first full
      draft.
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
| **new project: …** / **new voiceover** | starts a project from your files |
| **check the desk** | reads your notes, replies, builds the next version |
| **check the inbox** | files and learns from what you dropped |
| **practice: (link or file) — what you like** | a practice drill |
| **here's a tutorial: (link)** | learns from the explanation, then practices it |
| **save this look** / **use the … look as inspiration** / **delete the … look** | the looks catalogue |
| **deep review** | the top-to-bottom check, at the highest reasoning level |
| **start the scout** | starts the inbox scout on your Studio and puts its link in your Drive (Studio → Inbox scout link) |
| **something feels off about …** | investigates, explains, fixes the cause |

## 12. If something goes wrong

Say what you see in plain words; a screenshot helps. It investigates, tells you what happened, fixes the cause, and
writes it down so it doesn't happen again. Common cases:
- **The Studio is asleep**: it wakes it (about 3 minutes).
- **The scout link no longer works**: run `bash ~/work/scout/link.sh` again.
- **A review page won't load**: reload it, and say so if it persists.
- **Drive is slow**: it waits and retries by itself.
