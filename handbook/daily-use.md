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

## One chat per round
Long chats make an assistant forget its own rules and cost far more: the chat where the speed problems happened ran at
640,000 tokens (about $116 at list price). A fresh chat costs you nothing, because the state is saved. After a round is
saved: new chat, then `continue` or `check the desk`.

## If a chat stops (a usage limit, an error, a closed tab)
Nothing breaks. Work is saved at every checkpoint, so at most the last unsaved step is redone. Open a new chat and say
`continue`. A project another chat was holding frees itself after 3 idle hours (or say "take it over").

## Two projects at the same time
- Each chat takes one project and says which. `continue` picks the newest one nobody holds. To change project inside a
  chat: `switch to <project>`.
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
- Practice drills, references and the inbox need nothing: they live in the brain and in Drive.
- Antigravity serves the review page from its own machine (a link it gives you); Claude publishes it in your Claude
  account. Notes written on one are not visible on the other until you do the step above.

## The thinking setting (effort level)
- Your usual (Claude high, Neon high) is right for everything.
- Medium or low is fine for **using** the brain: builds, rounds, the inbox. Its rules arrive by themselves and its
  checks refuse mistakes.
- Changing the brain's own rules, skills or engines wants high; the deep review wants the highest.
- Slowness is rarely the setting: in the round you found slow, 35 of 53 minutes were renders, not thinking.
- To test medium: start a new chat, say "this round at medium", and compare how many notes the round needs.
