#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-1}"
if [[ -x .venv/bin/python ]]; then exec .venv/bin/python development_console.py "$@"; else exec python3 development_console.py "$@"; fi
