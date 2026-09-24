#!/usr/bin/env bash
# Sets up MiroFish (https://github.com/666ghj/MiroFish) locally for product/revenue
# simulations of Quorate. Installs only — does not start any services.
#
# MiroFish is AGPL-3.0: it is cloned outside this repo and must not be vendored in.
# Source install pulls PyTorch; the backend venv was ~7 GB on Linux (x86_64).
#
# Usage:
#   tools/mirofish/setup.sh            # source install (Node + Python/uv)
#   tools/mirofish/setup.sh --docker   # pull the Docker image instead
#
# Env:
#   MIROFISH_DIR   clone location (default: ../MiroFish, next to this repo)
set -euo pipefail

MIROFISH_REPO="https://github.com/666ghj/MiroFish.git"
MIROFISH_REF="39d849138ef254f6c737ab4c4705e5545dbe31d4" # pinned main @ 2026-09-24

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
MIROFISH_DIR="${MIROFISH_DIR:-$(dirname "$REPO_ROOT")/MiroFish}"
MODE="source"
[[ "${1:-}" == "--docker" ]] && MODE="docker"

die() { echo "error: $*" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || die "$1 not found. $2"; }

# --- prerequisites ---------------------------------------------------------
need git "Install git."
if [[ "$MODE" == "docker" ]]; then
  need docker "Install Docker Desktop / Engine."
  docker compose version >/dev/null 2>&1 || die "docker compose plugin not found."
else
  need node "Install Node.js 18+."
  need npm "Install npm (ships with Node)."
  need uv "Install uv: https://docs.astral.sh/uv/getting-started/installation/"
  node_major="$(node -p 'process.versions.node.split(".")[0]')"
  (( node_major >= 18 )) || die "Node 18+ required (found $(node -v))."
fi

# --- clone / update --------------------------------------------------------
case "$MIROFISH_DIR" in
  "$REPO_ROOT"|"$REPO_ROOT"/*) die "MIROFISH_DIR must be outside this repo (AGPL)." ;;
esac

if [[ -d "$MIROFISH_DIR/.git" ]]; then
  echo "==> Using existing clone at $MIROFISH_DIR"
  git -C "$MIROFISH_DIR" fetch --quiet origin
else
  echo "==> Cloning MiroFish into $MIROFISH_DIR"
  git clone --quiet "$MIROFISH_REPO" "$MIROFISH_DIR"
fi
git -C "$MIROFISH_DIR" -c advice.detachedHead=false checkout --quiet "$MIROFISH_REF"
echo "    pinned to $MIROFISH_REF"

# --- .env ------------------------------------------------------------------
ENV_FILE="$MIROFISH_DIR/.env"
if [[ -f "$ENV_FILE" ]]; then
  echo "==> $ENV_FILE exists, leaving it untouched"
else
  cp "$SCRIPT_DIR/env.qwen.example" "$ENV_FILE"
  chmod 600 "$ENV_FILE"
  echo "==> Wrote $ENV_FILE from env.qwen.example (fill in keys + base URL)"
fi

# --- install ---------------------------------------------------------------
if [[ "$MODE" == "docker" ]]; then
  echo "==> Pulling Docker image"
  (cd "$MIROFISH_DIR" && docker compose pull)
else
  echo "==> Installing Node + Python dependencies"
  (cd "$MIROFISH_DIR" && npm run setup:all)
fi

# --- validate .env (warn only; setup is still complete) --------------------
missing=()
for key in LLM_API_KEY LLM_BASE_URL LLM_MODEL_NAME ZEP_API_KEY; do
  val="$(grep -E "^${key}=" "$ENV_FILE" | head -1 | cut -d= -f2- || true)"
  [[ -z "$val" || "$val" == *your_* ]] && missing+=("$key")
done

echo
echo "Setup complete. Nothing has been started."
if (( ${#missing[@]} )); then
  echo "Still to fill in $ENV_FILE: ${missing[*]}"
fi
echo
if [[ "$MODE" == "docker" ]]; then
  echo "To start later:  cd \"$MIROFISH_DIR\" && docker compose up -d"
else
  echo "To start later:  cd \"$MIROFISH_DIR\" && npm run dev"
fi
echo "UI: http://localhost:3000   API: http://localhost:5001"
