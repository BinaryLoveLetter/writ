#!/usr/bin/env sh

set -eu

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ] || [ "${1:-}" = "/?" ]; then
  cat <<'EOF'
Usage:
  ./scripts/self_use_smoke_check.sh
  ./scripts/self_use_smoke_check.sh --help
  ./scripts/self_use_smoke_check.sh -h
  ./scripts/self_use_smoke_check.sh /?

Run the local self-use smoke check with default host/port settings.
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

exec "${PYTHON}" "${ROOT_DIR}/scripts/smoke_check.py" \
  --host 127.0.0.1 \
  --port 8000 \
  --wait-seconds 60 \
  --log-level info \
  --forwarded-allow-ips 127.0.0.1 \
  "$@"
