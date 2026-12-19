#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
export OPENBLAS_NUM_THREADS="${SYNPRE_BLAS_THREADS:-2}" OMP_NUM_THREADS="${SYNPRE_BLAS_THREADS:-2}"
if [[ ! -x .venv/bin/python ]]; then
    python3 -m venv .venv || { echo 'Ubuntu: sudo apt install python3-venv' >&2; exit 1; }
fi
if ! .venv/bin/python -c 'import numpy, PIL' >/dev/null 2>&1; then
    .venv/bin/python -m pip install -r requirements.txt
fi
if [[ "${1:-}" == --legacy-verify ]]; then shift;exec .venv/bin/python verify_legacy_interface.py "$@";fi
if [[ "${1:-}" == --field-verify ]]; then shift;exec .venv/bin/python verify_unified_field.py "$@";fi
if [[ "${1:-}" == --actuality-verify || "${1:-}" == --lf3-verify ]]; then shift;exec .venv/bin/python verify_lf3.py "$@";fi
if [[ "${1:-}" == --dyad-verify ]]; then shift;exec .venv/bin/python verify_lf3.py "$@";fi
if [[ "${1:-}" == --script-batch ]]; then shift;exec .venv/bin/python -m school.script_batch "$@";fi
if [[ "${1:-}" == --terminal ]]; then shift;exec .venv/bin/python syn2_terminal.py "$@";fi
if [[ "${1:-}" == --clique-benchmark ]]; then shift;exec .venv/bin/python -m school.clique_dual "$@";fi
if [[ "${1:-}" == --batch ]]; then shift;exec .venv/bin/python -m school.batch "$@";fi
if [[ "${1:-}" == --benchmark ]]; then shift;exec .venv/bin/python -m school.bench "$@";fi
if [[ "${1:-}" == --school04-verify ]]; then shift;exec .venv/bin/python verify_school04.py "$@";fi
if [[ "${1:-}" == --school03-verify ]]; then shift;exec .venv/bin/python verify_school03.py "$@";fi
if [[ "${1:-}" == --school-verify ]]; then shift;exec .venv/bin/python verify_school.py "$@";fi
if [[ "${1:-}" == --verify ]]; then shift;exec .venv/bin/python verify_syn2.py "$@";fi
# Default separate state and port; optional --port and --state are parsed by the server.
printf '\nSyn²Pre Core 3 LF3 / typed coupled field (mode: %s)\nStop the local server with Ctrl+C.\n\n' "${SYNPRE_CORE:-dyad}"
exec .venv/bin/python syn2lab.py "$@"
