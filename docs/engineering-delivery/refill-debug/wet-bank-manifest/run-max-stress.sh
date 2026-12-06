#!/bin/bash
set -euo pipefail
D="$(cd "$(dirname "$0")"&&pwd)"
cd "$D"
for model in pro elite; do
  for orientation in A-B B-A; do
    out="bank-max-stress-$model-$orientation"
    receipt="max-stress-test/proof-$model-$orientation.json"
    [[ -s "$receipt" ]] && continue
    if [[ ! -e "$out" ]]; then bash launch-max-stress.sh "$model" "$orientation"; fi
    if DNBOX_MAX_STRESS_ORIENTATION="$orientation" python3 -B score-max-stress.py 637 637 --series corrected --model "$model" >"$receipt.pending"; then
      mv "$receipt.pending" "$receipt"; cat "$receipt"
    else
      echo "Invalid or incomplete $model $orientation capture preserved." >&2
    fi
  done
done
