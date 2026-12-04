#!/bin/bash
set -euo pipefail
d=$(realpath "${DNBOX_LAB:?lab}")
build=$(realpath "$1")
id="$2"
plan=$(realpath "$3")
out="$d/measure/$id-idle"
mkdir -p "$d/measure"
test ! -e "$out"
DNBOX_STAGE_NATIVE=1 python3 -B "$d/fixture/stage.py" "$build/x0x-smk37.fwsc" "$d/fixture/867-900.objects" "$out" > "$out.stage" 2>&1
cd "$out"; mkdir -p work; sha256sum flash.bin > original.sha
"$d/dropin/pi32v2/bin/nm" "$build/smk37/x0x.elf" > symbols
export FM1_DNBOX_ABUF="$(awk '$NF=="abuf"{print $1;exit}' symbols)"
test -n "$FM1_DNBOX_ABUF"
export FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DUMPRAM="$PWD/ram" FM1_DNBOX_PCM="$PWD/pcm.raw"
export LD_LIBRARY_PATH="$d/alsa/lib:${LD_LIBRARY_PATH:-}"
"$d/emu/target/release/fm1-live" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 5500 --usb --lcd-only > run.log 2>&1
sha256sum -c original.sha
PYTHONPATH="$d/fixture" python3 -B "$d/fixture/verify-idle-ram.py" "$out" "$plan" idle > "$out.json"
cat "$out.json"
