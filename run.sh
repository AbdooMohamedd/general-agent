#!/usr/bin/env bash
# One command to run the agent: prepares .env, picks a free port, builds the
# images, starts SearXNG, and runs the agent CLI in your terminal.
#
#   ./run.sh "your task here"
#   ./run.sh               # then type the task at the prompt
set -euo pipefail

cd "$(dirname "$0")"

info()  { printf '\033[0;36m%s\033[0m\n' "$*"; }
warn()  { printf '\033[0;33m%s\033[0m\n' "$*"; }
error() { printf '\033[0;31m%s\033[0m\n' "$*" >&2; }

# `--build` (or `--rebuild`) forces an image rebuild; otherwise we build only
# when an image is missing, so normal runs start instantly.
FORCE_BUILD=false
if [ "${1:-}" = "--build" ] || [ "${1:-}" = "--rebuild" ]; then
  FORCE_BUILD=true
  shift
fi
image_exists() { docker image inspect "$1" >/dev/null 2>&1; }

# --- 1. Docker present? ------------------------------------------------------
if ! docker info >/dev/null 2>&1; then
  error "Docker is not running. Start Docker and try again."
  exit 1
fi

# --- 2. Ensure .env exists ---------------------------------------------------
if [ ! -f .env ]; then
  cp .env.example .env
  warn "Created .env from .env.example — add a model API key (e.g. GROQ_API_KEY)."
fi

# Load .env (export all assignments) for use in this script.
set -a; . ./.env 2>/dev/null || true; set +a

# --- 3. Warn if no model key is configured -----------------------------------
provider="${MODEL_PROVIDER:-groq}"
if [ "$provider" != "ollama" ]; then
  if [ -z "${GROQ_API_KEY:-}${OPENROUTER_API_KEY:-}${OPENAI_API_KEY:-}${DEEPSEEK_API_KEY:-}" ]; then
    warn "No model API key set in .env. The agent will not be able to run an LLM."
    warn "Get a free Groq key at https://console.groq.com/ and set GROQ_API_KEY in .env."
  fi
fi

# --- 4. Pick a free host port for SearXNG ------------------------------------
# Uses bash /dev/tcp to detect a listening port (works without extra tools).
port_in_use() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null && { exec 3>&-; return 0; } || return 1; }
find_free_port() {
  local p="$1"
  while port_in_use "$p"; do p=$((p + 1)); done
  echo "$p"
}
SEARXNG_PORT="$(find_free_port "${SEARXNG_PORT:-8080}")"
export SEARXNG_PORT
SANDBOX_IMAGE="${SANDBOX_IMAGE:-general-agent-sandbox:latest}"
export SANDBOX_IMAGE

# Host path of the workspace, so the sandbox can persist generated files to it.
mkdir -p workspace
if command -v cygpath >/dev/null 2>&1; then
  HOST_WORKSPACE_DIR="$(cygpath -w "$(pwd)/workspace")"   # Windows path for Docker Desktop
else
  HOST_WORKSPACE_DIR="$(pwd)/workspace"
fi
export HOST_WORKSPACE_DIR
info "SearXNG will be published on host port ${SEARXNG_PORT}."
info "Files the agent saves will appear in ./workspace"

# --- 5. Build images only when needed ----------------------------------------
if $FORCE_BUILD || ! image_exists "${SANDBOX_IMAGE}" || ! image_exists "general-agent:latest"; then
  info "Building images (first time or --build) — this can take several minutes once…"
  docker build -q -f docker/sandbox.Dockerfile -t "${SANDBOX_IMAGE}" . >/dev/null
  docker compose build agent
else
  info "Using existing images (run './run.sh --build' to rebuild)."
fi

# --- 6. Start SearXNG (background) -------------------------------------------
info "Starting SearXNG…"
docker compose up -d searxng

# --- 7. Run the agent CLI (foreground, interactive) --------------------------
# --no-deps: SearXNG is already up (step 6), so don't let `run` restart it
# (which would print container status to stderr).
info "Launching the agent. (Ctrl-C to stop.)\n"
docker compose run --rm --no-deps agent "$@"
