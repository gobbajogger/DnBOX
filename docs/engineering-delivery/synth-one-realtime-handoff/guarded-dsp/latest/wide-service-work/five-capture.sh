#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
p=$PWD/five-map
r=/workspace/scratch/dnbox-codegen-evidence/wide-partition-1-elite
scene="$r/elite-live-run/shift0"
stage="$r/elite-arp-stage"
cd "$p"
mkdir -p run/work
cd run
cp "$stage/seed.bin" flash.bin
export FM1_STRICT=1 FM1_NO_SKIP=1 FM1_BENCH_KEYS="@$scene/scene.keys"
export FM1_USB_SEND="$(cat "$scene/scene.usb")"
export FM1_DUMPRAM="$PWD/ram.bin" FM1_DNBOX_PCM="$PWD/stereo.s16le"
export FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" DNBOX_TIMING_MAP="$p/timing.map"
FM1_DNBOX_ABUF=$(nm -S "$r/x0x.elf" 2>/dev/null | awk '$NF=="abuf" {print $1}')
export FM1_DNBOX_ABUF
/workspace/scratch/dnbox-per-core-service/target/release/fm1-live --fwsc "$stage/bench.fwsc" --mhz 360 --shot 8000 --flash "$PWD/flash.bin" --usb >run.log 2>&1
for f in dma.jsonl ram.bin flash.bin stereo.s16le; do cmp "$scene/$f" "$f"; echo "Matched $f"; done
