#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
if [[ -x .venv/bin/python ]]; then PY=.venv/bin/python; else PY=python3; fi
if ! "$PY" -c 'import numpy, PIL' >/dev/null 2>&1; then
  python3 -m venv .venv
  .venv/bin/python -m pip install -r requirements.txt
  PY=.venv/bin/python
fi
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2
exec "$PY" lecture/live.py "$@"
