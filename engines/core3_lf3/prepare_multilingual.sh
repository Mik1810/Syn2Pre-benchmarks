#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if [[ ! -x .venv/bin/python ]]; then python3 -m venv .venv; fi
.venv/bin/python -c 'import numpy, scipy' >/dev/null 2>&1 || .venv/bin/python -m pip install -r requirements_multilingual.txt
# Any optional arguments (e.g. --spanish /path/spa-eng.zip) go to the corpus builder.
.venv/bin/python multilingual_corpus.py build "$@"
OPENBLAS_NUM_THREADS=1 .venv/bin/python multilingual_alignment.py
