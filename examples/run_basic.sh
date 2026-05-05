#!/usr/bin/env bash
# PRISM — one-command end-to-end smoke test.
#
# Requires:
#   - Python 3.12+ on PATH
#   - OPENAI_API_KEY exported in the environment (or present in ./.env)
#   - Optional: SEMANTIC_SCHOLAR_API_KEY for higher-throughput retrieval
#
# What it does:
#   1. Installs the backend package (editable) into the active venv.
#   2. Runs the unit tests (schema + 15-parallel + MCTS loop).
#   3. Fires a short quest (--rollouts 2 --depth 2) to keep the API bill tiny.
#   4. Prints the Discovery Pack markdown.

set -euo pipefail

# Load nvm if npm isn't on PATH
if ! command -v npm &>/dev/null && [[ -s "${HOME}/.nvm/nvm.sh" ]]; then
  # shellcheck disable=SC1091
  source "${HOME}/.nvm/nvm.sh"
fi

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="${ROOT_DIR}/backend"
VENV_DIR="${BACKEND_DIR}/.venv"

if [[ -z "${OPENAI_API_KEY:-}" && ! -f "${ROOT_DIR}/.env" ]]; then
  echo "OPENAI_API_KEY is not set and ${ROOT_DIR}/.env does not exist."
  echo "Copy .env.example to .env or export OPENAI_API_KEY before running."
  exit 1
fi

# Create a dedicated venv for PRISM if one doesn't exist
if [[ ! -d "${VENV_DIR}" ]]; then
  echo ">> Creating Python venv at ${VENV_DIR}"
  python3 -m venv "${VENV_DIR}"
fi

# Activate PRISM's own venv (not any parent project's venv)
# shellcheck disable=SC1091
source "${VENV_DIR}/bin/activate"

cd "${BACKEND_DIR}"

echo ">> Installing backend (editable)"
pip install -e . -q

echo ">> Running unit tests"
pytest -q

TOPIC="${1:-low-resource code generation for scientific Python}"
QUEST_ID="smoke-$(date +%s)"

echo ">> Launching quest '${TOPIC}' (id=${QUEST_ID})"
python -m prism.cli run \
  --topic "${TOPIC}" \
  --rollouts 2 \
  --depth 2 \
  --quest-id "${QUEST_ID}"

echo ">> Discovery Pack for ${QUEST_ID}:"
echo "--------------------------------------------------------------------"
python -m prism.cli pack "${QUEST_ID}"
echo "--------------------------------------------------------------------"
echo "Artifacts: ${ROOT_DIR}/results/${QUEST_ID}/"
