#!/bin/bash
set -euo pipefail
d=$(realpath "${DNBOX_RECOVERY_LAB:-/tmp/dnbox-lanefix}")
a=docs/engineering-delivery/native-ble-prototype/integrated-good/all-in-sram
export LD_LIBRARY_PATH="$d/alsa/lib:${LD_LIBRARY_PATH:-}"
export PYTHONPATH="$d/fixture"
p="$d/fixture/score-held.py"
sed 's@assert midi==.*@assert midi==([] if idle else "913058 923058 913458 923458 913758 923758 913b58 923b58 913e58 923e58 914158 924158".split())@' "$d/source/$a/peak-profile/sine-prescale/verify-minute-ram.py" > "$p"
run() (
    local arm=$1 order=$2 id="$1-$2" lab="$d"
    if [ "$arm" = control ]; then lab="$d/control"; fi
    local build="$lab/source/build/lane-$arm-verified" out="$d/route-held/$id"
    test ! -e "$out"
    DNBOX_STAGE_NATIVE=1 python3 -B "$d/fixture/stage.py" "$build/x0x-smk37.fwsc" "$d/fixture/$order.objects" "$out" >"$d/route-held/$id.stage"
    cd "$out"; mkdir -p work; sha256sum flash.bin > original.sha
    "$d/dropin/pi32v2/bin/nm" "$build/smk37/x0x.elf" >symbols
    export FM1_DNBOX_ABUF="$(awk '$NF=="abuf"{print $1;exit}' symbols)"
    test -n "$FM1_DNBOX_ABUF"
    export FM1_DNBOX_STAGE_WORDS="$(python3 "$d/route-symbols.py" symbols)"
    export FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DUMPRAM="$PWD/ram" FM1_DNBOX_PCM="$PWD/pcm.raw"
    export FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^'
    export FM1_USB_SEND='4400:913058;4400:923058;4403:913458;4403:923458;4406:913758;4406:923758;4409:913b58;4409:923b58;4412:913e58;4412:923e58;4415:914158;4415:924158'
    "$d/fm1-live-route-observer" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 8500 --usb --lcd-only >run.log 2>&1
    sha256sum -c original.sha
    python3 -B "$p" "$out" "$lab/all-sram-plan" >"$d/route-held/$id.json"
    jq '{peak_us,dma_scored_halves,dma_failed_edge_count,xruns,guard}' "$d/route-held/$id.json"
)
mkdir -p "$d/route-held"
for order in 867-900 900-867; do
    run control "$order" & a1=$!
    run candidate "$order" & a2=$!
    wait "$a1"; wait "$a2"
done

