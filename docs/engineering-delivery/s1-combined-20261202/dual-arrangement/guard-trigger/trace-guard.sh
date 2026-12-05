#!/bin/bash
set -euo pipefail
m=$1; p=$2; mode=$3
if [[ "$mode" == traced ]]; then
 export FM1_DNBOX_STAGE_WORDS=$(awk '{print $2}' "$m-guard-words.txt"|paste -sd, -)
fi
w=witness.sh; [[ "$p" != *-chi && "$p" != pchi-* ]] || w=witness-mixed.sh
REPLAY_VARIANT="$mode" bash "${w%.sh}-observer.sh" intedge "$m" "$p" 8500 0
