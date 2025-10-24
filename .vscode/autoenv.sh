#!/usr/bin/env bash
set -euo pipefail
if [[ -f "$PWD/.venv/bin/activate" ]]; then
  # shellcheck disable=SC1091
  source "$PWD/.venv/bin/activate"
  echo "[autoenv] Activated .venv"
else
  echo "[autoenv] .venv not found; using system/default Python"
fi
