---
name: setup
description: Get a machine and agent fully ready in one dedicated conversation, before any work - when the user says "set up", "set up everything", "get me ready", "first time", "new machine", "I'm on Antigravity now", "is everything ready?", or opens a fresh environment to prepare it. Installs what can be installed, then walks the user through each sign-in and key this machine needs, one at a time with a plain reason, verifies each, and ends with a ready summary so the next conversation can start working at once.
---

# Setup: one conversation that gets everything ready

The user (2026-12-02): "a dedicated chat to open and ask for the setup, and it guides me and makes sure everything is
ready, so I can open another chat and start working normally with the brain". They are not a coder: plain words,
one step at a time, never a wall of instructions.

1. **Install** what needs no one: `bash setup.sh` (a few minutes on a fresh machine). Then run
   `python -m editor checklist`. A computer for Antigravity: `handbook/set-up-antigravity.md` is the user's page for it
   (copy the repo, open the folder, GitHub, Drive, Colab); a new Lightning Studio or the scout:
   `handbook/new-studio-and-scout.md` (the steps are there, and the Studio's name goes in `studio.json`).
2. **Tell the user the plan in a few lines**:
   - what is already ready;
   - what needs them, with about how long each takes;
   - what is optional.

   Then go in that order: **needed now**, then **needed for some steps** (ask whether to do them now; the user
   usually prefers everything up front), then **optional** (offer, never push).
3. **One item at a time**. For each: one line on why it matters, what they will see, what they do. Then do your part
   and verify it before the next. The methods are in `docs/environment.md`:
   - **Google Drive**: the gcloud sign-in. You start it and give the link; the user approves and pastes the code
     (a one-time code is fine in chat; a password or key never is).
   - **GitHub** (Antigravity on a persistent machine): the user runs `gh auth login` once; walk them through its
     questions.
   - **Google Colab**:
     - Claude cloud: `python -m editor ready` restores it from the Studio when the Studio is running; otherwise it
       prints the link (with Drive's, at once), and `ready --code colab=<code>` finishes and saves it on the Studio.
     - Elsewhere: the link-and-code flow once.
   - **Lightning** (Claude cloud only, to wake the Studio): `lightning login --no-browser`, the link-and-code flow.
     It lasts 7 days on that machine.
   - **API keys** (Pexels, Pixabay, Freesound …), only if the user wants them now:
     - Claude: `request_credential` for the host (a secure form, never chat);
     - elsewhere: the user puts `KEY=value` in `.env`.

     Say where to get each key (the checklist lists it).
   - **Persistent machine**, ask first:
     - the score libraries (`python -m score.libs`, about 7 GB);
     - the inbox scout (`python -m editor.scout install` on a Studio; on a computer, serve it when wanted).
   - **Optional**: Drive on the user's own Google client (`docs/environment.md` → Google Drive → own client).
4. **Verify**: `python -m editor checklist` again, then `python -m editor doctor` for the detail. Nothing "needed now"
   may remain. A step that failed is said plainly, with what remains blocked and the next try.
5. **Finish** with a short summary:
   - what is ready, and which sign-ins last on this machine and which end with it (Claude cloud containers);
   - what was left optional, and how to add it later (just ask).

   Then: "You're ready. Open a new conversation and say *continue* (or *new project*)."
6. Commit and merge only if something in the repo changed (for example a fix the setup revealed).
