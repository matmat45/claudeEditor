# Where things run, and what costs money

The brain is software plus memory spread over a few places. Knowing which is which answers most of "why did it ask me
for …" and "what is this costing me".

| place | what it is | what it holds | when it sleeps or ends |
|---|---|---|---|
| **GitHub** (your repo) | the brain's memory: rules, lessons, code, every project's decisions | everything except media | never; the assistants save to it for you |
| **Google Drive** (the Studio folder) | your files | takes, footage, every render, the inbox | never; about 5 TB, yours |
| **Your Lightning Studio** | a cloud computer that works for the brain | downloads, the score instrument libraries (7 GB), Antigravity's helper models, the inbox scout | sleeps after about 10 idle minutes, wakes in about 3; its disk stays |
| **Google Colab** | rented GPUs for picture builds and AI models | nothing: a machine is borrowed for a job | stops 5 minutes after the last build |
| **The chat's own machine** | where the assistant runs | scratch space | Claude on the web: a new empty machine every chat; Antigravity: your own computer, which stays |

## Which assistant runs where
- **Claude on the web.** Every chat starts on a fresh empty machine, so the first reply asks for the sign-ins again, all
  at once. Your Lightning Studio is its helper for what its machine cannot do: downloads, the music libraries and
  Antigravity's fast helper models. Claude publishes the review pages as private pages in your Claude account.
- **Antigravity on your computer.** Your computer is the machine: sign-ins stay, nothing goes through Drive to reach
  it, the review pages are served from it. Heavy jobs still go to Colab; your Studio is optional.
- **Antigravity on the Studio** (in a terminal there): the same as your computer, with the Studio as the machine.

## Sign-ins, and how long they last
| sign-in | what it is for | how long |
|---|---|---|
| Google Drive | your files | as long as the machine lives; Claude on the web asks again each chat (about a minute, with the others) |
| Colab | the GPUs | the same; Claude restores it from your Studio when it can |
| Lightning | waking your Studio | 7 days on that machine |
| GitHub | saving the brain | stays on your computer; Claude on the web provides it |
| Antigravity's command-line tool | the helper models on your Studio | once, in a Studio terminal |
| API keys (Pexels, Pixabay, Freesound, ElevenLabs) | stock and sound libraries; optional | kept; never typed into a chat (a secure form in Claude, a private `.env` file in Antigravity) |

The only thing you ever paste into a chat is a one-time code.

## What costs money, and what the brain does about it
- **Colab compute units**, only while a machine runs. Machines stop by themselves; `colab usage` shows the balance
  (644 on 2026-12-04). Builds ask for a T4 and an L4 side by side, so you rarely wait on one.
- **Your Lightning Studio**: compute only while awake. Close its browser tab when you are done (an open tab keeps it
  awake). Its disk costs while idle, so the brain tidies it by itself (what it can rebuild, never Drive, never a
  project's research before you finish it). "show the storage" lists what is there.
- **Google Drive** is yours. A whole video takes 5 to 15 GB; Ma-Indar's own folders hold under 1 GB so far.
- **Your plans' usage limits** (Claude, Antigravity): long chats use far more than short ones, so one chat per round is
  also cheaper. A deep review is the biggest single use: do it when you will not need the assistant right after.
- **GitHub** costs nothing here. Who can read your repo is your choice (on github.com, the repo's **Settings**, *public*
  or *private*; `python -m editor doctor` shows which it is now). It holds text only (scripts, notes, decisions, code),
  never media, and a check keeps keys and email addresses out of it.
