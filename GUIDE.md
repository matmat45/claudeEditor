# Your guide to the studio brain

This guide is for you: setup, everyday work, what to expect, and why you can trust it. Whenever something you see
changes, or you ask how something works, the answer goes here; checks and the deep review keep it true. For the whole
picture, one short page per situation (setting up, a normal day, two projects, best habits, what changed lately), open
the **handbook** (`handbook/`: on GitHub, your repo → the handbook folder). The `docs/` folder is the assistants' manual,
not yours to read.

---

## 1. What it is, in one minute

The brain is one place (this repo, kept on GitHub, with your media in Google Drive) that holds everything for your
channels: the voice work, the picture, the sound and the scores, every lesson from your notes, every reference you
liked, every technique and tool that worked. It works the same with **Claude Code** or **Antigravity**: the knowledge lives in the repo, not in an AI's memory.

| You bring | The brain does everything else |
|---|---|
| scripts and voice takes | organising Drive, files and GitHub |
| your taste: notes on the review pages, vague is fine | research, footage, archives, licences |
| references and things you like | building the picture, composing the score, the mix |
| decisions when there is a real fork | learning from every note so the next pass lands closer |
| a sign-in now and then | checking its own work before you see it |

You never need to touch GitHub, code or the repo's folders: the brain saves everything itself, at every step.
Two things are called Studio: your **Lightning Studio**, a computer in the cloud that works for the brain, and the
**Studio folder** in your Google Drive, where your media lives. Pictures are built in Python (footage and maps
finished on Colab's GPUs, animation drawn frame by frame); on-screen text is set by **Remotion** (`motion/`).

### Why each part exists
Most parts came from your ideas. Each answers a need of the work, and studios keep the same (their names in brackets):

| part | what it's for |
|---|---|
| **Review desks** | you judge by watching and listening; nothing you'd see or hear changes without a round (dailies) |
| **Inbox and scout** | one place to hand over anything; the scout sends only the moments you marked (ingest) |
| **References** | what you admire elsewhere, measured, so the brain learns your taste (a reference reel) |
| **Channel style guide** | what holds across a channel's videos (audience, voice, what you rejected); each video finds its own look (a show bible) |
| **Library** | what worked, ready to reuse, with its licence, including skills and tools borrowed from other makers (an asset library) |
| **Practice drills** | a technique learned by imitation before it goes into a video (R&D) |
| **Looks** | a whole look you loved, ours or learned from someone else's video, to start a video from when you ask (a look book) |

Parts you haven't needed yet (looks, practice drills) cost nothing until you ask; if one hasn't earned its place after
a few videos, the deep review asks you about it. New ideas fit into these parts first; a new part has to earn its place.

---

## 2. The first time on a new machine or agent: one setup conversation

Open a **new chat** with the repo and say:

> **set up everything**

In Claude Code you can also type `/setup`. In Antigravity, open the repo folder and say the same words (copying the repo,
the GitHub sign-in, a new Lightning Studio: `handbook/set-up-antigravity.md`, `handbook/new-studio-and-scout.md`).

What happens:
1. It installs everything it can by itself (a few minutes), then shows a short checklist: what is **ready**, what is
   **needed now**, what is **needed for some steps**, and what is **optional**.
2. It walks you through each sign-in, **one at a time**, saying why: **Google Drive** (your takes, references,
   deliveries), **Google Colab** (the GPU builds), **Lightning** (your Lightning Studio: Claude in the cloud uses it
   for downloads, scores and the scout), **GitHub** (Antigravity only, so it can save the brain), and optional **API
   keys** for stock and sound libraries.
3. For each sign-in you open a link, approve, and paste back a **one-time code**: the only thing you ever paste into
   the chat. Keys go into a secure form (Claude) or a private settings file (Antigravity), never into the chat.
4. It checks everything again and ends with **"You're ready"**: about 10 to 15 minutes the first time.

**How long sign-ins last.** On your own computer or the Lightning Studio they stay; a new Claude chat starts fresh
(section 3). You can always ask **"is everything ready?"** to see the checklist.

---

## 3. Everyday: starting a work session

Open a new chat (in Claude: the **Editor** environment, which holds your Lightning Studio's key) and say one of these:
- **"continue"**: it picks up where things stand.
- **"new project: …"** or **"new voiceover"**: put your files in the Drive **inbox** first (section 5 says which).
- **"check the desk"**: you left notes on a review page.
- **"check the inbox"**: you dropped something in Drive.

At the start it checks itself, names the model and effort it runs on, and tells you in a few lines where each project
stands and what it will do next. If it says a **deep review is due**, see section 7.

**You never have to tell it to look at the brain.** It switches itself on in every chat, in Claude and in Antigravity: at
the start (and again after a long chat is squeezed down) it reads the state and the working rules, and every message you
send is matched against the lessons, your channel's rejected directions, the library and the skills before the agent
answers. To see it, say **"check the brain"**.

**In Claude you never run the setup again, and a new chat per round beats "compact".** Every new Claude chat is a
fresh machine: the assistant installs what is missing itself, and its **first reply** lists the sign-ins (Drive, Colab,
Lightning: open, approve, paste the one-time code; about a minute). You only say "continue"; "set up everything" is for
the first time on a new computer or agent. In one chat the sign-ins stay, even squeezed down, but a long chat forgets
its own rules and costs far more; a new one loses nothing, because every round is saved.

---

## 4. The review rounds: your main job

Everything you would see or hear goes to a **Review Desk**: a page with the video or audio where you leave a note at a
moment or over a section, **draw** on a frame (box, circle, arrow, pen, pin, even across several frames), rate shots
quickly, and pick in blind A/B tests when there is a real choice.

**Notes can be vague.** Examples from your own rounds, and what happened:

| your note | what the brain did |
|---|---|
| "this feels frantic, not seamless, the aesthetics of the map does not feel right" | turned a 3 s zoom into one slow 8.6 s move under the text, and regraded the map to the film's look |
| "no powerpoint presentation cliches please" | removed every counter and slide; text now only says what the picture can't |
| "the sudden silence feels weird" | no dead air any more: a build, then a tail that carries the drop |

Then say **"check the desk"**. It replies under every note with what it was, what it changed and where to look, builds
the next version, and writes down what it learned, so the same note never has to be given twice.

**How it reads a note.** As a feeling, not a ticket: "boring", "goofy", "PowerPoint", "immersive", "there must be a pro
way". It translates your words into craft (a dictionary in `docs/direction.md`, grown from your own), sweeps the whole
cut for the same problem, and designs the move instead of a default. Before you see a round it watches it back once, as
you would, and fixes its weakest moments; each round brings one idea you did not ask for, marked, so you can say no. A
new video's first picture round is its direction: two or three looks for this topic (stills or a short proof); you pick.

**What to expect**:
- Previews are **960×540 drafts** built from your originals: about 2½ minutes a minute of picture (text is drawn
  once, so changing it adds little; a change to the look alone re-runs only the finish, under a minute a scene);
  1080p once you like the direction. Each round says how it was made: where it ran, from what.
- The desk **streams**: it plays within seconds, and a jump loads only that part.
- The first rounds of a new video or a new channel need several notes. The trend is **fewer notes per round**, because
  your taste is written into the brain: your profile, the dictionary of your words, the style guide.

---

## 5. Feeding the brain: references, practice, tutorials, material

**Your Studio folder in Drive.** Everything lives in Google Drive → **Studio**; its **READ ME** explains every folder.
You only ever put things in the **inbox**; the brain files the rest. Each video gets a folder inside its channel's:
**input** (your take, script and transcript), **versions** (every round's render), **work** (the brain's, including what
it rebuilds the picture from: it stays) and **final** (the finished video, ready for you to upload). Please don't delete
or rename anything there: ask in chat; something the READ ME doesn't explain is a slip, so say so. Keep your
**rvc_project** folder: Ma-Indar's original take and voice versions live there, and Studio only links to them. If the old re-pacer repo is still on your GitHub, deleting it is your click
(Settings → Delete this repository); nothing needs it.

**Starting a new video.** Put three files in the inbox, loose or in one folder: the voice take (the WAV after RVC), the
direction script you gave Gemini, and Gemini's word-timed transcript. Then say **new project: …** with its title (and the
channel, if it isn't the one we're on). The brain makes the video's folder, files the three files and starts the voice
work. To keep files where they are, paste their Drive links instead: it links to them and moves nothing.

**The inbox** (Drive → Studio → **inbox**): drop anything. A note is optional; one word helps: **reference** (you like
the style, pacing or sound), **practice** (learn to do this), **whole look** (learn its entire look), **tutorial**, **use**
(material for a video). Add a project name if it is for one. You can also paste a link in chat with a line on what you like.

**What happens after you send something** (from the scout, or by dropping it). Nothing runs between chats, so it waits in
the inbox until a chat opens; every chat looks at its start, or say **"check the inbox"** (or **"practice: …"** to start
one at once). Then, in any assistant:
- **Everything is filed and given a first look in one go**: moved to its home with your note, measured, a card with your
  words. Nothing stays in the inbox, nothing is deleted, and you are told what each became.
- **The long work waits in a queue**: practice drills (an hour or two each) go one at a time, in the order the brain
  proposes: what a new video needs, then what the current video's next step needs, then what you marked "first" or
  "important", then the quickest. With **more than three** it asks you once: your order, or its?
- **References are learned together**: one is one data point; what several agree on becomes a rule marked provisional
  until a second video or reference confirms it. Anything with no note is asked about in one line, never guessed.

**What you show is what you want learned**, as a client shows an editor: you never have to say "practice". Every moment
you mark is studied, rebuilt until ours matches, pushed one step further, and kept as a tool with notes on when *not* to
use it; a whole look can be learned the same way. Every video re-tunes what it uses to its own topic, never pasted.
What it cannot do is hear: your ears decide.

**The inbox scout** is the fast way for long videos, links (YouTube, Shorts, Facebook reels …), pictures and sounds
(how to scout well: `handbook/teach-it-your-taste.md`; a fresh install: `handbook/new-studio-and-scout.md`):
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

**The looks catalogue**: a look you approved, or one learned from someone else's video (**learn this whole look**, or
*Whole look* in the scout: studied, proven on our material, kept on your word), saved whole with stills in Drive → Studio
→ **looks**. Never used on its own: say **use the *Night alert* look** with a new video's files and the whole first cut
is built in it, re-made for the new topic. **update the … look with this one** makes a video the look's next version
(**go back to the previous version** works); **show me the looks**, **keep / rename / delete the … look**.

---

## 6. Claude, Antigravity, and more than one project

- **One brain.** It lives on GitHub and in your Drive, never in an assistant's memory, so you can start in one and
  continue in the other; a chat tells you when your copy has fallen behind GitHub's and updates it first. Each uses its strengths: Claude uses your Lightning Studio for what its cloud machine can't do
  (downloads, the music libraries, Antigravity's fast helpers); Antigravity does those directly. Review pages: in
  Claude, pages in your Claude account; in Antigravity, the same page, served from its machine with a link.
- **One assistant per project at a time, any number of projects, any mix** (Claude and Antigravity, two of either). A
  chat that starts on a project leaves a small note in its Drive working folder; a second chat on the same project is
  warned (who, since when) and asks you: another project, wait, or **"take it over"** (when the other chat is closed).
  The note expires after 3 idle hours. They share only your Colab account and your Studio's four processors: small waits.
  **"Check the desk"** means this chat's project; with none held it picks the desk with unanswered notes, and asks if two have.
- **Switching assistants in the middle of a project.** Say **"check the desk"** to the one you leave: it reads your notes
  and saves its checkpoint. If you forgot, press **Notes to go** on the review page and paste the text to the other
  assistant (or save the file in the inbox). Practice drills, references and the inbox live in the repo and your Drive.
- **/learn in Antigravity** works: approve its proposal and the lesson lands in the brain for both assistants.

---

## 7. Keeping it top-tier: effort levels and the deep review

**Which model and effort when.** Day to day, your usual (Claude Opus high; Neon high in Antigravity). Medium, or another
model, is fine for *using* the brain (builds, rounds, the inbox). *Changing the brain's own rules, skills or engines*,
"review the last chat" and the deep review are **Opus at max**. Every chat's first line says what it runs on: if it says
Sonnet when you wanted Opus, switch in the model menu before it starts (a whole chat once ran on Sonnet unnoticed).
Slowness is rarely the setting (35 of 53 slow minutes were renders: lesson 69). To test medium on a round, say "this round
at medium"; afterwards, in a chat on Opus at max, **"review the last chat"** (what it changed, how many notes it needed).

**The deep review** (and the habits that give the best videos: `handbook/best-practices.md`). Every few weeks, or after each finished video, the start of a chat says **"deep review due"**. Open
a fresh chat at the **highest effort** and say:

> **deep review**

It checks the brain itself, asks another AI family to read it cold, reads the records of recent chats (Claude's itself;
Antigravity's from its machine, or an export in the inbox), reconciles every guide with what you said, curates the
library and retires what nothing uses. **It has a memory**: every finding is written down with the check that guards it;
each review re-proves those checks (it plants the old mistakes in a scratch copy, and the checks must object) and sees
whether anything fixed came back. A kind of mistake that comes back means its fix was too shallow, and the review digs
deeper. Then it tells you in plain words. No need to keep old chats for it.

---

## 8. What to expect, honestly

- **Is it ready? Yes, with edges.** Proven: the voice stage on a whole video; picture and score through seventeen rounds
  on Ma-Indar (the whole video as one draft since round 14). First times still ahead: 1080p, the final mix, publishing.
  When a chat cuts a corner anyway, say so: it is fixed, recorded and turned into a check.
- **Speed**: every animation is measured before it renders and must fit a budget (a few preview minutes render in
  minutes, not an hour); long renders are spread over Colab machines; only what changed renders again. Times come from
  the log. Builds went from 4.7 minutes per minute of picture to 1.7 over 75 builds; a slower run is flagged. Any
  assistant running the brain works this way.
- **A new tool's first run** costs more than the next: a machine and a model are set up once (3 to 6 minutes); the same
  kind of job after that is cheap, so a video's stills go in one batch (about a minute each after the first).
- **Is it truly self-improving?** In three ways that can be checked, yes: *what you tell it* becomes lessons, rules and
  checks that fire at every start and merge; *its own speed* is measured, and an idea that makes you wait is built before
  the next round; *the deep review* keeps a memory (section 7). The fourth is a habit, not a guarantee: **noticing a
  better method nobody asked for**; the brain makes skipping it hard (the retro, reminders in every message). Nothing runs between chats.
- **It cannot hear and only sees still frames**, and no other model listens for it: your ears decide, which is why the
  desks and blind tests exist. **First passes are not final**, early in a channel especially; each round makes the next better.
- **Occasional hiccups** (Drive slows, Colab's GPUs are busy, your Studio is asleep) it handles by itself: it waits and
  retries. Each case: `handbook/when-something-is-off.md`.
- **Costs**: a Colab build machine stops 5 minutes after the last build; your Lightning Studio sleeps after 10 idle minutes
  (close its tab when done; the scout stops by itself).
  - **Storage:** Drive is the store (Ma-Indar's folders hold under 1 GB of your 5 TB; a whole video 5 to 15 GB). Your
    Studio is a workbench: since you said so (2026-12-04) the brain tidies it itself, only what it can rebuild, never
    Drive without your yes. **"Show the storage"** lists what is there.

---

## 9. Why you can trust it

- **Nothing is lost:** every round's render goes to Drive by itself and is listed (Ma-Indar's rounds 9 to 17 were missed
  before this was automatic: their specs rebuild them); your takes and footage are never modified; decisions are saved
  with their reason ("round 4: …"); any step can be undone.
- **Your accounts and privacy:** no keys or passwords in chat or in the repo, no emails or account names in files, and
  your Drive files are never deleted or renamed by the agent (cleaning up the brain's own working files needs your yes).
- **Licences:** every outside asset is recorded with its source, licence and credit. Before publishing, it goes through
  the credits and any news excerpts with you.
- **Borrowed skills and tools:** only from makers with a reputation, at one fixed version, read in full before use;
  your verdicts decide whether they stay (section 5).
- **Honesty:** it reports what was verified and how, says plainly when something failed, and writes each mistake down
  as a lesson with the rule and the check that prevent it.
- **Best tool for the result** (its licence noted, never a veto), on Colab's GPUs; what worked or failed is kept in the
  library for every video (SHARP's real 3D camera beat the flat 2.5D, picked blind). **You stay in control:** nothing you
  see or hear changes without a desk round; taste calls and publishing are yours.

### How slips are caught
A slip is something left out of date or untrue: a folder added to Drive without its line in the READ ME, a promise nothing
keeps. Layers, each catching what the one before missed:
1. **One source, copies made from it** (the READ ME is written from the brain's own list), and things that must change
   together are named and checked together.
2. **The brain is in front of the assistant** in every chat (section 3), and automatic checks run at the start of every
   session and before every change is saved, on GitHub too. A check is only trusted once it has been seen to fail: the
   deep review plants each old mistake in a scratch copy and the check must object.
3. **A deep review now and then**, with fresh eyes from another AI, for what no check can see (section 7).
4. **The ratchet.** Every slip found, by you, the brain or a check, is fixed *and* turned into a new check.

Honestly: nothing catches every slip the moment it happens. A slip is caught by the next session's checks or the next
deep review at the latest, and once caught, its kind is closed. Your eye counts too: if something looks off, say so.
GitHub, where the brain is stored, runs the same checks on every change; if one fails, GitHub may email you "Run failed":
ignore it, the assistant fixes it before anything else is merged.

### How it stays simple as it grows
New tools, looks, drills and examples keep arriving; mess is the danger, not size. Five rules keep it tidy, each with
an automatic check: everything has **one home**, listed in the brain's index; **one current way** for each job (the old
one is retired in the same step, kept in the history); what the brain must read stays **short** (history sits below
it); each fact is **written once** (everything else points to it, and where a project stands is said only in its own
file); **nothing lives only in a chat** (what you say, ask or decide is written into the brain before a change is saved).
## 10. Your journey

1. **Day one**: the setup conversation (about 15 minutes).
2. **A new video**: put the voice take, its script and transcript in the inbox and say **new project: …**. Voice rounds
   on the audio desk until you sign off; picture in stretches of about a minute, a desk round each, with sound and a draft
   score from the first draft; 1080p once you like the direction; then the final mix and a publishing checklist.
3. **Along the way**: drop references; ask for practice drills when a technique catches your eye.
4. **When it is done**, say **"finish the project"**. It writes the retro from the log, learns over the whole video
   (rules, library promotions and retirements, the channel's style guide), lets go of the project, and lists what the
   Studio and Drive still hold (it trashes Drive files only with your yes). A deep review follows.
5. **The next video**: fewer rounds; the style guide, library and techniques carry over. A **new channel** starts a style
   guide of its own from what is already proven, never from scratch.

---

## 11. Phrases that work

| say | it does |
|---|---|
| **set up everything** | the setup conversation (new machine or agent) |
| **is everything ready?** | shows the setup checklist |
| **continue** | picks up where things stand |
| **switch to …** | lets go of this project and takes the other one |
| **new project: …** / **new voiceover** | makes the video's folder, files what you put in the inbox, starts the voice |
| **check the desk** | reads your notes, replies, builds the next version |
| **check the inbox** | files and learns from what you dropped |
| **practice: (link or file) — what you like** | a practice drill |
| **here's a tutorial: (link)** | learns from the explanation, then practices it |
| **save this look** / **learn this whole look** / **use the … look** / **show me the looks** | the looks catalogue (ours, or learned from someone else's video) |
| **update the … look with this one** / **go back to the previous version of the … look** | a look's versions |
| **keep / rename / delete the … look** | curating the catalogue |
| **check the brain** | shows what the brain says applies to what you are discussing |
| **finish the project** | the close-out: retro, lessons over the whole video, library, leftovers listed |
| **show the storage** / **clean the Studio** | what the Studio and Drive hold / tidies the Studio now (it also does so by itself) |
| **deep review** | the top-to-bottom check, at the highest reasoning level |
| **review the last chat** | the quick check: what the previous chat changed, and whether a lower effort level kept the brain intact |
| **start the scout** | starts the inbox scout on your Lightning Studio; its link lands in Drive (Studio → Inbox scout link) |
| **is there a ready-made skill for this?** | looks for one others already made, reads it, tries it on the task (section 5) |
| **learn from this skill: (link)** | reads it, then takes the skill, or the part we need, into the brain |
| **something feels off about …** | investigates, explains, fixes the cause |

## 12. If something goes wrong

Say what you see in plain words; a screenshot helps. It investigates, tells you what happened, fixes the cause, and
writes it down so it doesn't happen again. The common cases, each with what to say: `handbook/when-something-is-off.md`.
Something out of date (the READ ME, this guide, an answer you were given)? Say so: it is fixed, with a check.
