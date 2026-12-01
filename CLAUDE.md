@AGENTS.md

## Claude-specific notes
- Review Desks: publish with the Artifact tool, read notes and write replies with ArtifactData (`docs/desks.md`). In a
  new conversation, `Artifact action:"read"` a desk URL before publishing to it.
- Credentials in a Claude cloud session: an API key can be stored as a network secret for its host (the
  `request_credential` tool; the proxy injects it, so no `.env` is needed). `python -m editor doctor --online` sees it.
- Google Drive in a cloud container: `gcloud` sign-in with the user, and the token quirk in `docs/environment.md`.
- Screenshots of web pages and the desks: Playwright with the preinstalled Chromium (`docs/environment.md`).
