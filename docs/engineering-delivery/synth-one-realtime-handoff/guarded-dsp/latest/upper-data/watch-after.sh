#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
model=$1
code=/workspace/scratch/dnbox-codegen-evidence/stock-delay-upper-data-$model
# Start independently as soon as the normal live runner has written its stimuli.
while [[ ! -s "$code/$model-live-run/shift0/scene.usb" || ! -s "$code/$model-live-run/shift0/scene.keys" ]]; do
  if [[ -s "$model.log" ]] && rg -q 'Error|Traceback|AssertionError|failed' "$model.log"; then exit 1; fi
  sleep 6
done
python3 audit.py "$model" >"audit-$model.log"
python3 watch.py stock-delay-upper-data "$model" >"watch-upper-$model.log" 2>&1
