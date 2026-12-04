# claudeEditor — the studio brain

One repo for faceless documentary channels, end to end: **voice** (re-pacing, cleaning and treatment of an AI
voiceover), **picture** (edit, archive, stock, motion graphics, maps, text), **sound** (score, atmospheres, SFX, designed
with the picture), mix and delivery. It learns from every review round, reference, reusable and mistake, per channel,
so first attempts keep landing closer to final.

**If you are the user**: read `GUIDE.md`, your plain-words guide to setting up and working with the brain, and open
`handbook/` for one short page per situation (a new computer, two projects, best habits, what changed lately).

Start here: `AGENTS.md` (any agent) / `CLAUDE.md` (Claude Code). On any machine:
```
bash setup.sh               # installs what is missing, then: python -m editor doctor
python -m editor status     # where every project stands, and its next step
```

- `pacer/` voice stage · `editor/` picture stage, desks, doctor, status · `review-desk/` audio and video Review Desks
- `projects/` one folder per video · `channels/` style bibles · `references/` what the user admires, measured
- `library/` curated reusables (proven / trial / retired) · `docs/` workflow, voice, sound, desks, lessons, profile
- Media (takes, renders, footage, assets) lives in Google Drive, never in git.

History: the voice stage and Ma-Indar's record come from `matmat45/Tarik-re-pacer-and-audio-composer` (merged
2026-12-01; its retired score engine was left there, and the user chose to delete that repo on 2026-12-03).
