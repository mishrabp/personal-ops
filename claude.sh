#!/usr/bin/env bash
# One-shot setup for this project on WSL / Ubuntu. Run from anywhere:   ./claude.sh [--no-voice | --with-voice]
#
#   1. System packages (apt)          ffmpeg, Inter font, cairo runtime, poppler-utils (pdftotext)
#   2. Shared Python env (.venv)      every skill's packages, from the one list in pyproject.toml
#   3. Skill assets                   Noto emoji PNGs + Kokoro TTS model (infernetes-video setup.py)
#   4. Cloned-voice env               contexts/voice/.venv with Chatterbox (CPU PyTorch, ~3 GB). Installed when a
#                                     reference WAV exists in contexts/voice/ (or --with-voice); skip with --no-voice
#   5. Claude Code plugins            PROJECT scope, recorded in .claude/settings.json (playwright for job-autopilot)
#
# Rule: whenever a skill in .claude/skills/ needs a plugin or system package, add it here; a Python package goes in
# pyproject.toml. Then re-run.
# Safe to re-run: anything already present is skipped.
set -euo pipefail

cd "$(dirname "$0")"
ROOT="$(pwd)"
SKILL="$ROOT/.claude/skills/infernetes-video"
VOICE_DIR="$ROOT/contexts/voice"

VOICE_MODE="auto"
for arg in "$@"; do
  case "$arg" in
    --no-voice) VOICE_MODE="off" ;;
    --with-voice) VOICE_MODE="on" ;;
    *) echo "unknown option: $arg (use --no-voice or --with-voice)" >&2; exit 2 ;;
  esac
done

# ---------------------------------------------------------------- 1. system packages
# infernetes-video: ffmpeg/ffprobe encode and check videos; fonts-inter = house typography;
# libcairo2 = drawing library loaded by cairocffi.
# job-autopilot: poppler-utils = pdftotext, reads the user's PDF resumes.
# story-film: ffmpeg/ffprobe also cut, conform and QC the generated films.
APT_PACKAGES=(ffmpeg fonts-inter libcairo2 poppler-utils)
if command -v apt-get >/dev/null 2>&1; then
  missing=()
  for p in "${APT_PACKAGES[@]}"; do dpkg -s "$p" >/dev/null 2>&1 || missing+=("$p"); done
  if [ ${#missing[@]} -gt 0 ]; then
    echo "[1/5] system packages: installing ${missing[*]} (needs sudo)"
    sudo apt install -y "${missing[@]}"
  else
    echo "[1/5] system packages: ${APT_PACKAGES[*]} already installed"
  fi
else
  echo "[1/5] system packages: apt not found; install ${APT_PACKAGES[*]} with your package manager" >&2
fi

# Python env helpers: prefer uv (fast), fall back to venv + pip.
make_venv() {  # make_venv <dir>
  [ -x "$1/bin/python" ] && return 0
  if command -v uv >/dev/null 2>&1; then uv venv --python python3 "$1"; else python3 -m venv "$1"; fi
}
pip_install() {  # pip_install <venv dir> <pip args...>
  local venv="$1"; shift
  if command -v uv >/dev/null 2>&1; then uv pip install --python "$venv/bin/python" "$@"
  else "$venv/bin/python" -m pip install "$@"; fi
}

# ---------------------------------------------------------------- 2. project Python env
echo "[2/5] project Python env: .venv"
make_venv "$ROOT/.venv"
# Every skill's packages: [project].dependencies in pyproject.toml (read with tomllib, or a regex on Python 3.10).
deps="$("$ROOT/.venv/bin/python" - "$ROOT/pyproject.toml" <<'PY'
import re, sys
text = open(sys.argv[1], encoding="utf-8").read()
try:
    import tomllib
    deps = tomllib.loads(text).get("project", {}).get("dependencies", [])
except ImportError:
    m = re.search(r"^dependencies\s*=\s*\[(.*?)^\]", text, re.S | re.M)
    deps = re.findall(r'^\s*"([^"]+)"', m.group(1), re.M) if m else []
print("\n".join(deps))
PY
)"
if [ -n "$deps" ]; then
  echo "      pyproject.toml: $(echo "$deps" | wc -l) packages"
  req_tmp="$(mktemp)"; printf '%s\n' "$deps" > "$req_tmp"
  pip_install "$ROOT/.venv" -q -r "$req_tmp"; rm -f "$req_tmp"
else
  echo "      pyproject.toml: no packages listed"
fi

# ---------------------------------------------------------------- 3. skill assets
echo "[3/5] infernetes-video assets: emoji + Kokoro model"
"$ROOT/.venv/bin/python" "$SKILL/scripts/setup.py"

# ---------------------------------------------------------------- 4. cloned-voice env (Chatterbox)
want_voice="no"
if [ "$VOICE_MODE" = "on" ]; then want_voice="yes"
elif [ "$VOICE_MODE" = "auto" ] && compgen -G "$VOICE_DIR/*.wav" >/dev/null; then want_voice="yes"; fi
if [ "$want_voice" = "yes" ]; then
  echo "[4/5] cloned-voice env: $VOICE_DIR/.venv (Chatterbox, CPU PyTorch)"
  mkdir -p "$VOICE_DIR"
  make_venv "$VOICE_DIR/.venv"
  # The check also loads Chatterbox's Perth watermarker, which silently becomes None when its imports fail.
  if "$VOICE_DIR/.venv/bin/python" -c "import chatterbox, perth; assert perth.PerthImplicitWatermarker" >/dev/null 2>&1; then
    echo "      chatterbox-tts already installed"
  else
    # CPU wheels for PyTorch (no GPU in WSL here); avoids ~2 GB of CUDA libraries.
    # setuptools<81: resemble-perth (Chatterbox's watermarker) still imports pkg_resources, removed in setuptools 81.
    if command -v uv >/dev/null 2>&1; then
      pip_install "$VOICE_DIR/.venv" chatterbox-tts "setuptools<81" --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match
    else
      pip_install "$VOICE_DIR/.venv" chatterbox-tts "setuptools<81" --extra-index-url https://download.pytorch.org/whl/cpu
    fi
  fi
  echo "      narrate: INFERNETES_VOICE_DIR=contexts/voice contexts/voice/.venv/bin/python \\"
  echo "               .claude/skills/infernetes-video/scripts/voice/synthesize.py <topic>/src/voiceover.txt <topic>/src/audio"
else
  echo "[4/5] cloned-voice env: skipped (no reference WAV in contexts/voice/; use --with-voice to force)"
fi

# ---------------------------------------------------------------- 5. Claude Code plugins (project scope)
# Marketplaces other than claude-plugins-official, as "name=source" (owner/repo, git/https URL, or path).
# Example: "ai-agent-kits=https://github.com/mishrabp/ai-agent-kits.git"
MARKETPLACES=(
)
# Plugins as "plugin@marketplace", each with a comment saying which skill needs it.
PLUGINS=(
  "playwright@claude-plugins-official"   # job-autopilot: browser for job search and no-account ATS application forms
)

if [ ${#MARKETPLACES[@]} -eq 0 ] && [ ${#PLUGINS[@]} -eq 0 ]; then
  echo "[5/5] plugins: none required by this project yet"
elif ! command -v claude >/dev/null 2>&1; then
  echo "[5/5] plugins: Claude Code CLI not found. Install it first: https://code.claude.com/docs" >&2
  exit 1
else
  known_marketplaces="$(claude plugin marketplace list 2>/dev/null || true)"
  for entry in "${MARKETPLACES[@]}"; do
    name="${entry%%=*}"; source="${entry#*=}"
    if grep -qw -- "$name" <<<"$known_marketplaces"; then
      echo "[5/5] marketplace $name: already added"
    else
      echo "[5/5] marketplace $name: adding from $source"
      claude plugin marketplace add --scope project "$source"
    fi
  done
  # "Already installed" means enabled in THIS project's .claude/settings.json; a user-scope install doesn't count,
  # because the project setting is what travels with the project.
  for plugin in "${PLUGINS[@]}"; do
    if [ -f "$ROOT/.claude/settings.json" ] && grep -qF -- "\"$plugin\"" "$ROOT/.claude/settings.json"; then
      echo "[5/5] plugin $plugin: already installed (project scope)"
    else
      echo "[5/5] plugin $plugin: installing (project scope)"
      claude plugin install --scope project "$plugin"
    fi
  done
fi

# job-autopilot: the Playwright plugin drives Google Chrome (/opt/google/chrome/chrome); install it once (needs sudo).
if [ -x /opt/google/chrome/chrome ]; then
  echo "[5/5] browser for Playwright: Google Chrome already installed"
elif command -v npx >/dev/null 2>&1; then
  echo "[5/5] browser for Playwright: installing Google Chrome (needs sudo)"
  npx -y playwright install --with-deps chrome
else
  echo "[5/5] browser for Playwright: npx (Node.js) not found; install Node.js, then re-run" >&2
fi

# Not installable from a script; printed so nobody misses them.
echo "Manual, per user (job-autopilot):"
echo "  - LinkedIn/Dice Easy Apply: install the Claude in Chrome extension and sign in to LinkedIn and Dice in that Chrome."
echo "  - Gmail job alerts and confirmations: connect Gmail under claude.ai > Settings > Connectors."
echo "Done. Start a new Claude Code session in this folder to load skills and plugins."
