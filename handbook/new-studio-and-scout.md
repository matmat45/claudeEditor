# A new Lightning Studio, and the inbox scout

## When you need this
You lost your Studio, or want a fresh one. Nothing important lives only there: the brain is on GitHub and your media is
in Drive. What a new Studio does not have: the instrument libraries (7 GB, downloaded again), the bridge program, the
Antigravity sign-in on it, the saved Colab sign-in, and the scout. Claude on the web does the work; you paste two things.

## Setting it up
1. On lightning.ai create a Studio (the free CPU tier is enough). Note its **name** and its **teamspace**.
2. In a Claude chat: "set up the new Studio: its name is …, its teamspace is …". The assistant writes them into
   `studio.json` (under `lightning_studio`: the only place the brain remembers the name), then gives you **one line**
   to paste into the Studio's terminal. Google then shows a code to paste back. That installs the *bridge*: the small
   program that lets Claude on the web give the Studio jobs through your Drive.
3. The assistant installs the rest through the bridge: ffmpeg, the downloader, Node, Antigravity's command-line tool
   (Google's own installer, from its install page at antigravity.google/docs/cli/install) and the scout
   (`python -m editor.scout deploy`), and the score libraries if you want scores here (it asks first).
4. **You, once, in the Studio's terminal:** run `~/.local/bin/agy` and sign in with your Google account (the helper
   models). This one cannot go through chat: its sign-in waits only 60 seconds.
5. Ask "is everything ready?": it checks the Studio, the bridge, Antigravity and the scout.

Two cautions. If the old Studio still exists, stop or delete it: two Studios would both answer the same bridge. And an
open browser tab on a Studio keeps it awake (it costs): close it when you are done.

**Antigravity on the Studio instead of on your computer:** follow [set-up-antigravity.md](set-up-antigravity.md) in the
Studio's terminal. No bridge is needed: the Studio is the machine.

## The inbox scout
A small web page on your Studio. Paste a link or drop a file, mark the moments and frames you like (on the same desk
as the reviews), say what it is for (reference, practice, whole look, use, tutorial), press **Send to inbox**. Only what you marked
travels to Drive: the clips, the frames, and your words.
- **Start it:** in any chat say `start the scout`. Within a few minutes your private link is in Drive → Studio → "Inbox
  scout link". The link is new each time, and the scout switches itself off 15 minutes after you stop, so the Studio can
  sleep.
- **Without a chat:** on lightning.ai open your Studio, run `bash ~/work/scout/link.sh` in its terminal, open the link
  it prints, then close the Studio's tab.
- **Fresh install or update:** a Claude chat runs `python -m editor.scout deploy`; Antigravity on the Studio runs
  `python -m editor.scout install`. The doctor tells when it is out of date.
- **On your own computer, no Studio:** `python -m editor.scout serve --host 127.0.0.1 --no-key`, then open
  `http://localhost:8770`.
- **If a link is refused** (Instagram, TikTok and Facebook sometimes are): upload the file instead.
- **What happens to what you send** and how to scout well: [teach-it-your-taste.md](teach-it-your-taste.md).
