# A normal day, two projects, two assistants

## The shape of a work session
1. Open a **new chat** and say what you want: `continue`, `check the desk`, `check the inbox`, `new project: …`,
   `practice: …`. The full list of phrases is in `GUIDE.md` §11.
2. In Claude on the web the first reply gives you every sign-in link at once. Open each, approve, paste the one-time
   code. While you do, it reads your notes and plans.
3. It tells you where things stand and what it will do, then works step by step. Each step that changes what you see or
   hear ends with a **round** on a review page (a desk).
4. You watch or listen, leave notes (vague is fine), and come back: `check the desk`.
5. It replies under every note, builds the next version, saves a **checkpoint**, and tells you what to watch for.

You never have to mention the brain: it is switched on in every chat, and every message you send is matched against it.
Say `check the brain` if you want to see what applies.

## One chat per round, and what a new chat asks of you
- **In Claude on the web every new chat is a fresh machine, and you never run the setup again.** The assistant installs
  what is missing by itself, and its first reply lists the sign-ins (Drive, Colab, Lightning). Open each link, approve,
  paste the one-time code: about a minute. Then you only say `continue` or `check the desk`.
- **`set up everything`** is for the first time on a new computer or assistant, and for a new Studio. In Antigravity on
  your own computer the sign-ins stay, so a new chat asks for nothing.
- **A new chat per round beats compacting.** Inside one chat the sign-ins stay, even after a compact, and the brain's
  rules are loaded again by themselves. But a long chat forgets its own rules and costs far more: the chat where the
  speed problems happened ran at 640,000 tokens (about $116 at list price). A new chat costs only the minute of
  sign-ins, and loses nothing, because every round is saved. Compact only to finish a round you are in the middle of.
- A chat left idle for hours can lose its machine too: coming back to it may ask for the sign-ins again.

## If a chat stops (a usage limit, an error, a closed tab)
Nothing breaks. Work is saved at every checkpoint, so at most the last unsaved step is redone. Open a new chat and say
`continue`. A project another chat was holding frees itself after 3 idle hours (or say "take it over").

## Two projects at the same time
- Each chat takes one project and says which. `continue` picks the newest one nobody holds. To change project inside a
  chat: `switch to <project>`.
- **`check the desk` with several projects**: it means the project this chat holds (it named it in its first reply). If it
  holds none, it picks the project whose desk has notes it has not answered, and asks you once if two have. You can
  always say `check the desk for <project>`.
- Two chats on the **same** project: the second is warned (who, since when) and asks you: another project, wait, or
  "take it over" if the other chat is closed. They would overwrite each other's rounds otherwise.
- Two chats in one folder of the same computer: one moves to its own folder (the assistant sets it up).
- What they share: your Colab account (machines go to whoever asks first, so expect small waits) and your Studio's four
  processors. Neither is a problem, only a queue.

## Claude and Antigravity on the same project (one at a time)
- Say `check the desk` to the one you are leaving: it reads your notes and saves its checkpoint. Then start the other
  with `continue`.
- Forgot? On the review page press **Notes to go**: it hands you your notes as text. Paste them to the other assistant
  (or save the file in the inbox) and it loads them. A page published before 2026-12-04 has no such button until the
  next round republishes it.
- **A change made in one assistant reaches the other** when the other starts a chat: the first thing a chat does is
  compare its copy of the brain with GitHub's and say if it is behind. Claude on the web always starts from the latest;
  Antigravity on your computer is told and updates first.
- Practice drills, references and the inbox need nothing: they live in the brain and in Drive.
- Antigravity serves the review page from its own machine (a link it gives you); Claude publishes it in your Claude
  account. Notes written on one are not visible on the other until you do the step above.

## The model and the thinking setting (effort level)
- **The first line of every chat names its model and effort.** Check it. If it says Sonnet (or anything) when you wanted
  Opus, switch in the model menu before it starts: a whole chat once ran on Sonnet and nobody noticed for six hours.
- Your usual (Claude Opus high, Neon high) is right for everything.
- Medium or low is fine for **using** the brain: builds, rounds, the inbox. Its rules arrive by themselves and its
  checks refuse mistakes. Inventing a **new move** or a video's direction is design work: high does it; medium follows
  the library and the video's direction and says "this needs a new move".
- Changing the brain's own rules, skills or engines, `review the last chat` and the deep review: **Opus at max**; the
  brain flags it when another model is asked.
- Slowness is rarely the setting: in the round you found slow, 35 of 53 minutes were renders, not thinking.
- **To test medium:** open a new chat, set it to medium, say `continue` and "this round at medium" (the assistant writes
  it in the round's record). Afterwards, in a new chat on Opus at max, say **`review the last chat`**. It lists what that chat
  changed, flags anything inside the brain's own rules, skills, engines or checks (medium may not rewrite those), reads
  the breadcrumbs it left, and compares the notes the round needed with the earlier rounds. It does not need to be this
  chat: any new one will do, and a fresh one is cheaper.
