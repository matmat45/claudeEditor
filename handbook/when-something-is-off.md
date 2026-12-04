# When something feels off

Say what you see in plain words; a screenshot helps. The assistant investigates, tells you what happened, fixes the
cause, and adds a check so that kind of slip cannot come back. You can start with **"something feels off about …"**.

| what you see | what it means | what to do |
|---|---|---|
| a new Claude chat asks for sign-ins again | normal: each chat starts on a fresh machine | open the links, approve, paste the one-time codes |
| the chat's first line names a model you did not choose (Sonnet when you wanted Opus) | the model menu was on another model when the chat opened | switch in the model menu before it starts; deep reviews and changes to the brain are Opus at max |
| the assistant never mentions the brain, or breaks a rule you know | a slip (the start-up rules should prevent it) | say `check the brain`, then say what it broke: it becomes a check |
| a chat is very long and sluggish, or forgets things | long chats lose their own rules | start a new chat and say `continue`; nothing is lost |
| you hit a usage limit mid-work | nothing breaks | wait for the reset, new chat, `continue`; at most the last unsaved step is redone |
| "your Studio is asleep" or a step waits about 3 minutes | the Studio wakes by itself | wait, or ask "is everything ready?" |
| the review page will not load, or the video stalls | a browser or connection problem | reload; if it persists, tell the assistant (it rebuilds the page) |
| Drive says "quota exceeded" or is slow | Google shares one allowance among many apps | it waits and retries by itself; a 5-minute setup in Google Cloud gives you your own (ask for "your own Google client") |
| a build or a round took far too long | a slow route was chosen, or a machine was busy | ask "why did this take so long?": it must answer from the log; slow rounds become fixes |
| a sign-in link will not open, or a code is rejected | the code expired or was used | ask for a fresh link; codes are one-time and short-lived |
| the scout link no longer works | it closed after 15 idle minutes | say `start the scout` again |
| two chats worked on the same project | they overwrite each other's rounds | tell both which project is whose; the second is warned automatically |
| you want an earlier version back | every version is kept | name the round: it rebuilds from that round's decisions |
| you changed your mind on a rule | the newest word wins, the old one stays in the history | say it; it is recorded and replaces the old rule |
| a GitHub "Run failed" email | an automatic check failed | ignore it: the assistant fixes the cause first |
| the assistant says something out of date (the guide, the READ ME, this handbook) | a slip | say so: it is fixed and gets a check |

## If you are unsure where things stand
Say `continue` (or "where were we"): it reads each project's saved state, tells you in a few lines where things are and
what it will do next, and waits for your yes on anything that changes what you see or hear.

## If you think it is wasting your money
Ask: "what did the last round cost in time?" (it reads the log), "show the storage", and for Colab `colab usage`. The
brain reports times from its log, never from memory, and a code-drawn render projected to take far longer than its
budget is refused until it explains why.
