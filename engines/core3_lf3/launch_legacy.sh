#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

# Prefer the sensory dashboard; also support the original 2.0 release.
if [[ -f lab.py ]]; then
    entry=lab.py; state=raw_language_browser.json; port=8773
elif [[ -f browser.py ]]; then
    entry=browser.py; state=browser_state.json; port=8772
else
    echo 'Copy launch.sh into the SynPre directory containing lab.py or browser.py.' >&2
    exit 1
fi

if [[ ! -x .venv/bin/python ]]; then
    echo 'Creating Python environment...'
    python3 -m venv .venv || { echo 'On Ubuntu, install python3-venv: sudo apt install python3-venv' >&2; exit 1; }
    .venv/bin/python -m pip install -r requirements.txt
elif ! .venv/bin/python -c 'import numpy' >/dev/null 2>&1; then
    .venv/bin/python -m pip install -r requirements.txt
fi

if [[ "${1:-}" == "--terminal" ]]; then
    shift
    exec .venv/bin/python terminal.py "$@"
fi
url="http://127.0.0.1:$port"
# Refuse to launch a second server on an occupied port.
.venv/bin/python - "$port" <<'PY'
import socket, sys
with socket.socket() as s:
    if s.connect_ex(('127.0.0.1', int(sys.argv[1]))) == 0:
        sys.exit('Port already in use. Stop the existing server or open its browser page.')
PY
printf '\nSynPre: %s\nState: %s\nStop with Ctrl+C.\n\n' "$url" "$state"
# Open the browser only after the local server responds.
if command -v xdg-open >/dev/null 2>&1 && [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
    (
        for ((i=0;i<60;i++)); do
            if .venv/bin/python -c 'import sys, urllib.request; urllib.request.urlopen(sys.argv[1], timeout=0.5).close()' "$url/status" >/dev/null 2>&1; then
                xdg-open "$url" >/dev/null 2>&1 || true
                exit 0
            fi
            sleep 0.25
        done
    ) &
fi
exec .venv/bin/python "$entry" --state "$state" --port "$port"
