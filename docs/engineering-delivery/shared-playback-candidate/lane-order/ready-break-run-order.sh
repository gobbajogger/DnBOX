#!/bin/bash
set -euo pipefail
d=$(realpath "${DNBOX_RECOVERY_LAB:-/tmp/dnbox-room-native}")
l="/tmp/dnbox-room-native/lane-ready-break"
b="$l/source/build/lane-legacy-room"
export LD_LIBRARY_PATH="$d/alsa/lib:${LD_LIBRARY_PATH:-}" PYTHONPATH="$d/fixture"
run() (
    local sel=$1 order=$2 id="$1-$2" o="$l/runs/$1-$2"
    test ! -e "$o"
    DNBOX_STAGE_NATIVE=0 python3 -B "$d/fixture/stage.py" "$b/x0x-smk37.fwsc" "$d/fixture/$order.objects" "$o" >"$l/runs/$id.stage"
    cd "$o"; mkdir -p work; sha256sum flash.bin > original.sha
    "${LEGACY_NM:-$d/dropin/pi32v2/bin/nm}" "$b/smk37/x0x.elf" >symbols
    sym(){ awk -v sym="$1" '$NF==sym {print $1;found=1;exit} END {if(!found) exit 2}' symbols; }
    export FM1_DNBOX_ABUF="$(sym abuf)"
    export FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DUMPRAM="$PWD/ram" FM1_DNBOX_PCM="$PWD/pcm.raw"
    rs="$(sym eng_diag_s1_route)"
    watches="$(sym eng_c1_mask),$(sym eng_stage),$(sym eng_c1_next),$(sym eng_job_arg),$(sym eng_diag_commit_phase),$(sym eng_diag_commit_admits)"
    export FM1_DNBOX_ROUTE_SELECTOR="$rs:$sel:8150" FM1_DNBOX_ROUTE_TRACE="$PWD/route.trace:$watches"
    export FM1_BENCH_KEYS='8250:SEQ PLAY,8300:SEQ PLAY^'
    export FM1_USB_SEND='9100:913058;9100:923058;9103:913458;9103:923458;9106:913758;9106:923758;9109:913b58;9109:923b58;9112:913e58;9112:923e58;9115:914158;9115:924158'
    "$d/emu/target/release/fm1-live" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 13200 --usb --lcd-only >run.log 2>&1
    sha256sum -c original.sha
    python3 -B "$l/score-order.py" "$o" "$sel" >"$l/runs/$id.json"
    jq '{route_counts, peak_us,dma_scored_halves,dma_failed_edge_count,xruns,guard}' "$l/runs/$id.json"
)
mkdir -p "$l/runs"
if (( $# == 0 )); then set -- 867-900 900-867; fi
for order in "$@"; do
    if [[ $order == 867-900 ]]; then normal=2; else normal=1; fi
    run "$normal" "$order" & a1=$!
    run "$((normal|12))" "$order" & a2=$!
    wait "$a1"; wait "$a2"
done
