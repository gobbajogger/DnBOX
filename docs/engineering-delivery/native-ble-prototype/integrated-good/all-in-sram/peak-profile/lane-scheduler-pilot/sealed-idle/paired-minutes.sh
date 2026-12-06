#!/bin/bash
set -euo pipefail
p=$(realpath "${LANE_RECEIPTS:?persisted receipts/build directory}")
lab=$(realpath "${DNBOX_LAB:?runtime lab}")
root=$(cd "$(dirname "$0")" && pwd)
order=${1:?867-900 or 900-867}
case "$order" in 867-900|900-867) ;; *) exit 2 ;; esac
for variant in candidate control; do
    f="$lab/measure/lane-$variant-idle.json"
    test -s "$f"
    jq -e '.dma_refill_verified and .guard==0 and .xruns==0' "$f" >/dev/null
    cp "$f" "$p/receipts/"
done
pids=()
for variant in control candidate; do
    (
        id="lane-$variant"
        if [ "$variant" = control ]; then guard_ref="$p/control-plan"; else guard_ref="$p/all-sram-plan"; fi
        bash "$root/run-minute.sh" "$p/$variant" "$order" "$id"
        out="$lab/measure/$id-$order"
        PYTHONPATH="$lab/fixture" python3 -B "$p/fixture/verify-minute-ram.py" "$out" "$guard_ref" >"$p/receipts/$id-$order-ram.json"
        cp "$out.json" "$out.stage" "$p/receipts/"
    ) & pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
