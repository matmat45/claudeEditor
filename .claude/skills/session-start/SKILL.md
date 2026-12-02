---
name: session-start
description: Orient at the start of a working session, on any machine or agent - when a session begins fresh, or the user says "continue", "where were we", "pick up where we left off". Installs what is missing, reports what the machine can do, asks only for the access the next step needs, finds each project's checkpoint and resumes from it. A dedicated setup conversation ("set up everything", "new machine", "first time") is the skill setup.
---

# Session start

If `python -m editor checklist` shows items **needed now**, and the user wants to work rather than to set up,
handle only those (or suggest a setup conversation: skill `setup`), then continue.

1. **Environment**: `bash setup.sh` (idempotent; ends with `python -m editor doctor`). Read the doctor's last section:
   what this machine can do now.
2. **Latest work**: a session can open on a branch that lacks recent work. Compare with the remote
   (`git fetch origin`, `git log --oneline -3 origin/main` and the branches): if `main` is behind a working branch,
   open a pull request and merge it yourself (standing permission, `AGENTS.md` → who does what), then work from the
   newest state. Mention it to the user in one line, no GitHub details.
3. **Where we are**: `python -m editor status` (projects, newest first: channel, stage, next step, desks). Read
   `AGENTS.md`, `docs/user-profile.md`, the channel bible and the project's `README.md` history.
4. **Access, only as needed** for the next step (`docs/environment.md`):
   - Drive (fetching a take, delivering, assets, the inbox): start the gcloud sign-in, give the user the URL, wait for
     the code. Same for the Colab CLI and the Antigravity CLI when the step uses them. In a Claude cloud container these
     logins end with the container (`docs/environment.md` → sign-ins).
   - An API key (stock, sound): in a Claude cloud session use `request_credential` for the API host; elsewhere ask the
     user to put `KEY=value` in `.env` at the repo root. Never ask them to paste a key into chat.
   - Colab (GPU): through the Colab CLI, driven by you; the user only signs in.
5. **Rebuild caches** the next step needs, and only those (disk is a working set: `python -m editor cache`): e.g. `python -m pacer fetch <p>` then
   `python -m pacer prepare <p>` for the voice; the project README says what its stage needs.
6. **Inbox**: once Drive is signed in, list `Studio/inbox/` (`studio.json → inbox`); if anything is there, process it
   (`docs/inbox.md`) or say what is waiting.
7. **Health**: the doctor ends with `repo health`. If it reports problems, run `python -m editor selftest` and fix them
   before the next step: a stale doc misleads every agent after you (`docs/health.md`).
8. **Practice**: `python -m editor status` shows the practice drills. A drill in progress continues when the user asks,
   or when there is no project step to take (skill `practice`). "Practice mode" from the user means drills, not
   project work.
9. **Better methods for the next step**: `python -m editor improve --for <next step's word>` (`docs/improve.md` →
   triage). Pick at most one or two items on the path and mark them `trying`; mention them in one line.
10. **Tell the user in a few lines**: what is set up, what is missing (and whether it blocks the next step), where each
   unfinished project stands, and the next step you propose. Then continue, step by step (`AGENTS.md` → how we work).
