#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
nm=$1 mode=$2 order=$3
build="$d/stacked/build/native-$mode"
[[ $mode != base ]] || build="$d/base/build/native-cost"
out="$d/minute/$mode-$order"
soak="$d/base/docs/engineering-delivery/s1-combined-20261202/dual-arrangement/three-minute-soak"
mkdir -p "$d/minute"
python3 -B "$d/fixture/stage.py" "$build/x0x-smk37.fwsc" "$d/fixture/$order.objects" "$out" > "$out.stage" 2>&1
cd "$out"; mkdir -p work
sha256sum flash.bin > original.sha
"$nm" "$build/smk37/x0x.elf" > symbols
export FM1_DNBOX_ABUF="$(awk '$NF=="abuf"{print $1;exit}' symbols)"
test -n "$FM1_DNBOX_ABUF"
python3 -B "$soak/run.py" --plan performance-60 > plan.json
test "$(jq '.events|length' plan.json)" = 256
test "$(jq -c '.window_ms' plan.json)" = '[4500,64500]'
export FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DUMPRAM="$PWD/ram" FM1_DNBOX_PCM="$PWD/pcm.raw"
export FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^'
jq -r '.events|map((.[0]|tostring)+":"+.[1])|join(";")' plan.json > tape.txt
export FM1_USB_SEND="$(cat tape.txt)"
export LD_LIBRARY_PATH="$d/alsa/lib:${LD_LIBRARY_PATH:-}"
"$d/emu/target/release/fm1-live" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 64500 --usb --lcd-only > run.log 2>&1
sha256sum -c original.sha
