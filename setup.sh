#!/usr/bin/env bash
# One-command environment for this repo, on any Linux/macOS machine or cloud session (Windows: use WSL).
# Idempotent; safe to re-run. ~2-4 min on a fresh container. Ends with `python3 -m editor doctor`, which says what is
# ready, what is missing and how to provide it (tools, models, credentials).
set -uo pipefail
cd "$(dirname "$0")"
ok(){ printf '  ok   %s\n' "$1"; }; miss(){ printf '  MISS %s\n' "$1"; }
echo "== system tools"
for t in ffmpeg ffprobe git python3; do command -v $t >/dev/null && ok $t || miss "$t (install it: apt-get install -y $t / brew install $t)"; done
command -v node >/dev/null && ok "node $(node -v)" || miss "node (needed for the picture stage: Remotion, desk checks) https://nodejs.org"
echo "== python packages"
pip3 install -q -r requirements.txt 2>&1 | tail -2
python3 -c "import torch, torchaudio" 2>/dev/null || \
  pip3 install -q torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu 2>&1 | tail -2
python3 -c "import numpy, scipy, soundfile, librosa, pyloudnorm, parselmouth, uroman, torch, torchaudio, PIL, cv2, pedalboard, transformers" \
  && ok "voice + picture python deps" || miss "python deps (see the pip output above)"
echo "== picture engine (motion/: Remotion)"
if command -v npm >/dev/null; then (cd motion && { [ -d node_modules ] || npm ci --no-audit --no-fund 2>&1 | tail -1; }) && ok "motion/node_modules"; else miss "npm (picture engine)"; fi
echo "== Colab GPUs (google-colab-cli; sign-in: docs/environment.md -> Colab)"
export PATH="$HOME/.local/bin:$PATH"
if ! command -v colab >/dev/null; then
  if command -v uv >/dev/null; then uv tool install -q google-colab-cli --with keyrings.alt 2>&1 | tail -1
  else pip3 install -q google-colab-cli keyrings.alt 2>&1 | tail -1; fi
fi
command -v colab >/dev/null && ok "colab CLI" || miss "colab CLI (pip install google-colab-cli keyrings.alt)"
echo "== the Studio (lightning-sdk: Claude cloud sessions reach the user's Lightning Studio through it)"
python3 -c "import lightning_sdk" 2>/dev/null || pip3 install -q lightning-sdk 2>&1 | tail -1
python3 -c "import lightning_sdk" 2>/dev/null && ok "lightning-sdk" || miss "lightning-sdk (pip install lightning-sdk)"
echo "== downloads for the inbox scout and practice drills (yt-dlp: kept current, sites change often)"
python3 -m pip install -q -U yt-dlp 2>&1 | tail -1
command -v yt-dlp >/dev/null || [ -x "$HOME/.local/bin/yt-dlp" ] && ok "yt-dlp" || miss "yt-dlp (pip install -U yt-dlp)"
echo "== skills visible to every agent"
# a Windows checkout without symlink support turns the link into a small text file: replace it (link, or a copy)
if [ -e .agents/skills ] && [ ! -d .agents/skills ]; then rm -f .agents/skills; fi
[ -e .agents/skills ] || ln -s ../.claude/skills .agents/skills 2>/dev/null || cp -r .claude/skills .agents/skills
[ -d .agents/skills ] && ok ".agents/skills -> .claude/skills (Antigravity, other agents)" || miss ".agents/skills link (copy .claude/skills there)"
echo
python3 -m editor doctor
