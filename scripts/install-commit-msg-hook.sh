#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY_SCRIPT="${SCRIPT_DIR}/install-commit-msg-hook.py"

if command -v python3 >/dev/null 2>&1; then
  exec python3 "$PY_SCRIPT" "$@"
elif command -v python >/dev/null 2>&1; then
  exec python "$PY_SCRIPT" "$@"
elif command -v py >/dev/null 2>&1; then
  exec py -3 "$PY_SCRIPT" "$@"
else
  printf 'ERROR: Python runtime not found (tried python3, python, py).\n' >&2
  exit 1
fi
