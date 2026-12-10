#!/usr/bin/env sh

set -eu

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ] || [ "${1:-}" = "/?" ]; then
  cat <<'EOF'
Usage:
  ./scripts/self_use_verification.sh
  ./scripts/self_use_verification.sh --help
  ./scripts/self_use_verification.sh -h
  ./scripts/self_use_verification.sh /?

Run the local self-use verification workflow (self_use_verification.py) and
forward any extra arguments to it.
EOF
  exit 0
fi

if [ -x "${ROOT_DIR}/.venv/bin/python" ]; then
  PYTHON="${ROOT_DIR}/.venv/bin/python"
elif [ -x "${ROOT_DIR}/.venv/Scripts/python" ]; then
  PYTHON="${ROOT_DIR}/.venv/Scripts/python"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON="python"
else
  echo "Error: Python executable not found. Please activate your environment first." >&2
  exit 1
fi

exec "${PYTHON}" "${ROOT_DIR}/scripts/self_use_verification.py" "$@"
