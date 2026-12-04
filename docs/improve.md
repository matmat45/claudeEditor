# Getting faster and better every job (the improvement loop)

The user (2026-12-02): "is there one responsible for efficiency, like todos to figure out faster approaches, and deliver
better quality, plans on how to make a certain work faster and better ... you scored something, maybe you realize at the
end that there is a better way to achieve what you did significantly faster and better, you make a todo, in next run you
decide if you want to test something or tackle a todo if its relevant to the task at hand ... the mindset can be applied
to EVERYTHING. the goal after all is to continuously improve to get better and faster results every time ... to
eventually deliver a pro level results faster with few or no required iterations."

`docs/learning-loop.md` turns the user's notes and my mistakes into rules: it reacts. This loop is the other half. My
own observations while working become a **backlog** of better methods. Each item is tried when a task passes by it,
measured, then **adopted or dropped**. A **ledger** of how long each job took shows whether we are actually faster.

## Where things live
| what | where |
|---|---|
| the backlog: ideas for faster, better, more creative work, each with its evidence | `improve/backlog.json` |
| the ledger: how long each job took (builds append to it automatically) | `improve/ledger.jsonl` |
| the view: open items ranked, filtered by the task at hand; ledger trends | `python -m editor improve [--for <word>]`, `improve ledger`, `improve scoreboard` (faster? regressions) |
| the end-of-project retro | `projects/<p>/retro.md` |

## The loop
1. **Triage (at the start of every task, 2 minutes).** Run `python -m editor improve --for <task word>` (score,
   type, build, voice, colab, qa ...). Pick at most one or two items that lie *on the path* of this task. Take an item
   when:
   - the task would use it anyway;
   - trying it costs no more than about a quarter of the task's time; and
   - the result can be measured.

   Mark it `trying`.

   When the task is new to us and has no method yet, or ours is weak, take a few minutes to find the best way before
   building. The user: "a premium way must exist".
   - **Research** how the best people do it.
   - **Borrow** what others already solved (skill `borrow`). The user (2026-12-03): "why not cheating by looking at
     reputable ready made skills". A skill, plugin, MCP server or open-source tool from a maker we trust may do the
     job, or its hard part: take it whole, or learn the part we need, after reading it. The view above lists what the
     library already holds for the task, borrowed skills included.
   - **Engineer** it when nobody has it. The user (2026-12-02): "not just search but obviously engineer,
     cause the web does not have the la cream de la cream for everything". Start from first principles: what the
     viewer's eye and ear actually perceive, what a real player or editor does, and what our machines can compute.
     Then design the method, prototype it on one shot or a few bars, and measure it against the known way.

   An invented method goes into the backlog as kind `engineer` until it has been tried.
2. **Try it safely.**
   - A speed change must give the same output (frames compared by PSNR, audio by a null test) and a better ledger time.
   - A quality or taste change goes to the user like any other change. Use a blind A/B on the desk when it is a fork;
     otherwise name it in the round message.
   - Never chain several unseen experiments into one round: one experiment per round keeps the user's notes readable
     (`AGENTS.md` → how we work, rule 1).
   - The user's deliverable comes first: an experiment that fails is reverted and the round goes out on the known
     method.
3. **Retro (at the end of every job: a build, a round, a score render).** Answer in one or two lines each. Every answer
   that suggests a change becomes a backlog item with numbers.
   - **Where did the time go?** (`python -m editor improve ledger`) Was the slowest step waiting, computing, or me
     redoing work?
   - **What did I redo, and why?** Rework means a missing check, or a preview that came too late.
   - **What did I check by hand that a tool could check?** A rule checked by hand twice becomes a lint.
   - **If I started this job again now, what would I do differently?**
   - **If no tool or method for this existed, what would I build?** The answer is often better than the
     tool we reached for.
   - **Where did quality come from: the method, or extra rounds?** What would have got it right the first time?
4. **Close the item.**
   - `adopted`: the change is in the code or docs, and the item says where. A reusable also goes to `library/catalog.json`.
   - `dropped`: the item stays, with the reason and the numbers, so nobody tries it blindly again.

   Either way, write the measured result in `result`.
5. **Project retro (at the end of every video).** Write `projects/<p>/retro.md`:
   - hours per stage, from the ledger;
   - rounds to sign-off per element (voice, each picture section, score);
   - the notes that could have been avoided;
   - the three backlog items most worth doing before the next video.

## A backlog item (`improve/backlog.json`, a list)
```
{ "id": "area.short-name",                 area: picture | sound | voice | workflow | qa
  "kind": "speed" | "quality" | "craft" | "tooling" | "engineer" | "borrow" | "research" | "measure",
  "status": "idea" | "trying" | "adopted" | "dropped" | "ask-user",
  "seen":  {"project", "when", "what"},     the observation that started it, with numbers
  "idea":  "the better way",
  "gain":  "expected effect, in numbers where possible",
  "impact": 1-3, "freq": 1-3, "cost": "S" | "M" | "L",    S ≈ under an hour, M ≈ a few hours, L ≈ a day or more
  "try_when": ["words that name the tasks it belongs to"],
  "test":  "how we will know it worked",
  "result": "what happened (adopted / dropped), with numbers",
  "created": "YYYY-MM-DD" }
```
- Ranking: `impact × freq ÷ cost` (S = 1, M = 2, L = 3). Items that would change something the user decided (for
  example keeping a GPU warm, when they asked for machines to stop after every job) are `ask-user`: they are raised
  with the user, never done silently.
- Items come from my retros, from the user's notes (when a note reveals a slow or weak method, not only a taste call),
  from QA passes, from research, from ready-made skills and tools worth trying (kind `borrow`), and from methods I
  design myself. Ideas without numbers are fine; the trial adds the numbers.

## Skills, tools and docs are part of the loop
A step that was skipped, a doc that misled, or a check done by hand twice becomes a sharper skill step, a `selftest`
check or a tool (`docs/health.md`). The method improves along with the output.

## The scoreboard (what "better" means)
- **Minutes per draft build** of a minute of picture, and of a score render (ledger).
- **Rounds to sign-off** per element, and **notes per round**: fewer means the first passes are landing.
- **Notes that repeat an old rule**: each one is a check we did not run (it should become a lint).
- The user's words: "a masterpiece in one shot" is the target.
