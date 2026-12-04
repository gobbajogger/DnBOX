#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
pr=$1; mode=$2
log="$d/native-$mode.log"
until test -s "$d/$mode/build/native-$mode/x0x-smk37.fwsc" || grep -q 'ld failed' "$log"; do sleep 0.5; done
test -s "$d/$mode/build/native-$mode/x0x-smk37.fwsc"
for order in 867-900 900-867; do
 bash "$d/launch.sh" "$pr/nm" "$mode" "$order" > "$d/opt-$mode-$order.log" 2>&1 &
 pids+=("$!")
done
bad=0; for p in "${pids[@]}"; do wait "$p" || bad=1; done; exit "$bad"
