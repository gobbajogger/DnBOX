#!/bin/bash
set -euo pipefail
d=${DNBOX_RECOVERY_LAB:-/tmp/dnbox-room-native}
report="$d/minute-stock"
build=$(realpath "$1"); order=$2; typ=$3
out="$report/$typ-$order"
mkdir -p "$report"
test ! -e "$out"
DNBOX_STAGE_NATIVE=0 python3 -B "$d/fixture/stage.py" "$build/x0x-smk37.fwsc" "$d/fixture/$order.objects" "$out" >"$out.stage"
cd "$out"; mkdir -p work; sha256sum flash.bin > original.sha
"$d/llvm/bin/llvm-nm" "$build/smk37/x0x.elf" >symbols
sym(){ awk -v sym="$1" '$NF==sym{print $1;found=1;exit} END {if(!found) exit 2}' symbols; }
export FM1_DNBOX_ABUF="$(sym abuf)"
export FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DUMPRAM="$PWD/ram" FM1_DNBOX_PCM="$PWD/pcm.raw"
# Stay with natural routing for the minute; held isolation used the fixed mask.
export FM1_DNBOX_ROUTE_TRACE="$PWD/route.trace:$(sym eng_c1_mask)"
export FM1_BENCH_KEYS='8250:SEQ PLAY,8300:SEQ PLAY^'
if [[ $order == 867-900 ]]; then p="$d/fixture/plan.json"; else p="$d/fixture/mirrored-plan.json"; fi
jq -ce '.window_ms|.==[4500,64500]' "$p" >/dev/null
jq -ce '.events| length==256' "$p" >/dev/null
jq -r '.events|map((.[0]+4700|tostring)+":"+. [1])|join(";")' "$p" >tape.txt
export FM1_USB_SEND="$(cat tape.txt)"
export LD_LIBRARY_PATH="$d/alsa/lib:${LD_LIBRARY_PATH:-}" PYTHONPATH="$d/fixture"
{ time "$d/emu/target/release/fm1-live" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 69200 --usb --lcd-only; } >run.log 2>&1
sha256sum -c original.sha
python3 -B "$d/legacy-route-lab/score-minute-stock.py" "$out" > "$out.json"
jq '{peak_us, active, xruns, guard}' "$out.json"
