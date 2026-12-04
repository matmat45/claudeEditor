# Set up Antigravity on your own computer

Once per computer, about 15 minutes. Most of it is the assistant working and you approving a few sign-ins.

## What you need first
- Antigravity, signed in with your Google account.
- A free GitHub account. Saving the assistant's work to GitHub always needs your login (the setup walks you through
  it); copying the repo needs it only if the repo is private (`python -m editor doctor` says which it is).
- A Mac or Linux computer, or Windows with WSL (a small Linux inside Windows: the brain's scripts need it; ask the
  assistant to walk you through WSL first).

You do **not** install Python, ffmpeg or Node by hand: the setup lists what is missing and gives you one command for
each.

## The steps
1. **Copy the repo onto the computer** (GitHub calls it "cloning"). The easy way: the GitHub Desktop app (sign in,
   choose `claudeEditor`). Or in a terminal `git clone https://github.com/matmat45/claudeEditor.git` (it asks for your
   GitHub login if the repo is private; the app handles that for you). Put it in a normal folder in your home folder,
   not inside a folder that Google Drive, iCloud or Dropbox syncs (syncing and the brain's constant saving fight each
   other).
2. **Open that folder in Antigravity** as your project. That is all it takes for Antigravity to find the brain: it
   reads `AGENTS.md`, finds the skills, and runs the brain's start-up rules from `.agents/hooks.json`. If it asks
   whether to trust the folder or allow its hooks, say yes: those hooks are how every chat starts with the brain loaded.
3. **Start a new chat and say `set up everything`.** The assistant installs what it can (`bash setup.sh`: the Python
   tools, the picture engine, Colab's command-line tool, the downloader), shows a short checklist (ready, needed now,
   needed for some steps, optional), then walks you through each sign-in, one at a time.
4. **The sign-ins, in the order you will meet them:**
   - **GitHub.** Will it ask? The brain's setup does (Antigravity itself signs in with your Google account), because
     the assistant must save every step to GitHub for the next chat and the other assistant. It runs `gh auth login`
     with you: choose GitHub.com, HTTPS, log in with a web browser, paste the one-time code. Until then the checklist
     says "needed now".
   - **Google Drive.** Google's command-line tool (`gcloud`; the assistant tells you how to install it if it is
     missing) opens your browser: pick your account and approve. It asks for access to Drive (Google offers no smaller
     choice); the brain only reads a video's input folder and writes to that video's own folders.
   - **Colab.** A link and a one-time code.
   - **Keys** (Pexels, Pixabay, Freesound, ElevenLabs): optional. Skip until a step needs one; they go into a private
     `.env` file, never into the chat.
   - **Big downloads are asked first.** The instrument libraries for scores are about 6.4 GB: say yes only if you will
     compose scores on this computer (your Studio can do it instead).
5. It ends with **"You're ready"**. Open a new chat and say what you want: `continue`, `new project: …`, `check the desk`.

## What is different from Claude on the web
- **Sign-ins stay**, so no sign-in round at the start of each chat.
- **The review pages (desks) come from your computer.** The assistant starts a small program and gives you a link that
  looks like `http://localhost:8765`. Your notes are saved in the project folder and kept with the brain. Keep the link
  open while you review; if you closed the program, ask the assistant to start it again.
- **Heavy jobs** run on your computer or on Colab; your Lightning Studio is optional here (see
  [new-studio-and-scout.md](new-studio-and-scout.md)).
- **The start-up rules work the same**: every chat gets the state and the rules, every message is matched against the
  brain. Say `check the brain` to see what applies.

## If something does not work
- The hooks need `python` (or `python3`) on the computer. If neither exists the brain does not load: ask the assistant
  to run `python -m editor doctor`; it names the fix.
- If an assistant answers without ever mentioning the brain, say so: that is a slip. Then say `check the brain`.
- Using Claude and Antigravity on the same project: [daily-use.md](daily-use.md).
