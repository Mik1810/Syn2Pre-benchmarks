#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
export SYNPRE_CORE=dyad SYNPRE_DYAD_FEEDBACK=1
if [[ $# == 0 ]];then exec bash launch.sh --port 8787 --state core3_lf3_checkpoint.json;fi
if [[ $# == 1 && "$1" == --terminal ]];then exec bash launch.sh --terminal --state core3_lf3_checkpoint.json;fi
exec bash launch.sh "$@"
