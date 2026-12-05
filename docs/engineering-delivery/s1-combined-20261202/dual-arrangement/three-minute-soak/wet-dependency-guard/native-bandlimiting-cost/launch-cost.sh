#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
pr=$1
for order in 867-900 900-867; do
 (
  until test -s "$d/runs/base-$order/ram" && test -s "$d/runs/stage-$order/ram" &&
   grep -q '^flash: 0 erases / programs' "$d/runs/base-$order/run.log" &&
   grep -q '^flash: 0 erases / programs' "$d/runs/stage-$order/run.log"; do sleep 0.5; done
  python3 -B "$d/verify.py" "$order" > "$d/stage-$order.json"
  window=$(jq -er '.peak|[.lo,.hi]|join(":")' "$d/stage-$order.json")
  bash "$d/launch.sh" "$pr/nm" cost "$order" "$window"
  python3 -B "$d/charge.py" "$order" "$pr/nm" "$pr/objdump" > "$d/charge-$order.json"
 ) > "$d/cost-$order.status" 2>&1 &
 pids+=("$!")
done
bad=0; for p in "${pids[@]}"; do wait "$p" || bad=1; done; exit "$bad"
