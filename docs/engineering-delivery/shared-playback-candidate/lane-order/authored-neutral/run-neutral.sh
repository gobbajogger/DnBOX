#!/bin/bash
set -euo pipefail
d=$(realpath "${DNBOX_RECOVERY_LAB:-/tmp/dnbox-room-native}")
b=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
o_root="$b/paired"
built="$b/source/build/lane-legacy-room"
sha=d551f4270d00ba6f2be17ee81d92fa557913b427150ad73afce3f2fe77604587
elfsha=1b7bbb175b70b596eabcc95733e1c3aa598c3827f65a7698eb11cf5411616e76
printf '%s  %s\n' "$sha" "$built/x0x-smk37.fwsc" "$elfsha" "$built/smk37/x0x.elf" | sha256sum -c
export LD_LIBRARY_PATH="$d/alsa/lib:${LD_LIBRARY_PATH:-}" PYTHONPATH="$d/fixture"
run() (
    local sel=$1 order=$2 name="$2-$1" o="$o_root/$2-$1"
    test ! -e "$o"
    DNBOX_STAGE_NATIVE=0 python3 -B "$d/fixture/stage.py" "$built/x0x-smk37.fwsc" "$d/reopen-authored-808/$order.objects" "$o" >"$o_root/$name.stage"
    cd "$o"; mkdir work; sha256sum flash.bin > original.sha
    "$d/llvm/bin/llvm-nm" "$built/smk37/x0x.elf" >symbols
    sym(){ awk -v sym="$1" '$NF==sym {print $1;found=1;exit} END {if(!found) exit 2}' symbols; }
    export FM1_DNBOX_ABUF="$(sym abuf)"
    export FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DUMPRAM="$PWD/ram" FM1_DNBOX_PCM="$PWD/pcm.raw"
    rs="$(sym eng_diag_s1_route)"
    watches="$(sym eng_c1_mask),$(sym eng_stage),$(sym eng_c1_next),$(sym eng_job_arg),$(sym eng_808_split),$(sym eng_808_peer_ticks)"
    export FM1_DNBOX_ROUTE_SELECTOR="$rs:$sel:8150" FM1_DNBOX_ROUTE_TRACE="$PWD/route.trace:$watches"
    export FM1_BENCH_KEYS='8250:SEQ PLAY,8300:SEQ PLAY^'
    export FM1_USB_SEND='9100:913058;9100:923058;9103:913458;9103:923458;9106:913758;9106:923758;9109:913b58;9109:923b58;9112:913e58;9112:923e58;9115:914158;9115:924158'
    "$d/emu/target/release/fm1-live" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 13200 --usb --lcd-only >run.log 2>&1
    sha256sum -c original.sha
    python3 -B "$b/score-neutral.py" "$o" "$sel" "$order" >"$o_root/$name.json"
    jq '{selected,physical_presets,expected_mask,mode3_completed,route_counts,dma_failed_edge_count,peak_us,xruns,guard}' "$o_root/$name.json"
)
mkdir -p "$o_root"
if (( $# == 0 )); then set -- 35-38:7 35-38:11 38-35:7 38-35:11; fi
for key in "$@"; do
    case "$key" in
      35-38:7|38-35:7) sel=9;;
      35-38:11|38-35:11) sel=10;;
      *) echo "unknown test pair $key" >&2; exit 2;;
    esac
    order=${key%:*}
    run "$sel" "$order" & a1=$!
    run "$((sel+4))" "$order" & a2=$!
    result=0
    wait "$a1" || result=1
    wait "$a2" || result=1
    (( result == 0 ))
    python3 -B "$b/compare-neutral.py" "$o_root" "$key" >"$o_root/${key/:/-}.comparison.json"
    jq '{order,route,mode3_completed,dma_failed_before_after,peak_us_before_after,first_differing_half}' "$o_root/${key/:/-}.comparison.json"
done
