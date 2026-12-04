#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
mode=$1 order=$2
case "$mode" in
 legacy) p="$d/merge/build/legacy-merged-control"; native=0; syms="$d/vendor-nm";;
 native) p="$d/merge/build/native-good-final"; native=1; syms="$d/llvm-dropin/pi32v2/bin/nm";;
 phaser) p="$d/phaser/build/native-good-phaser"; native=1; syms="$d/llvm-dropin/pi32v2/bin/nm";;
 *) exit 2;;
esac
out="$d/heavy/$mode-$order"; mkdir -p "$d/heavy"
DNBOX_STAGE_NATIVE="$native" python3 -B "$d/fixture/stage.py" "$p/x0x-smk37.fwsc" "$d/fixture/$order.objects" "$out" > "$out.stage" 2>&1
cd "$out"; mkdir -p work; sha256sum flash.bin > original.sha
"$syms" "$p/smk37/x0x.elf" > symbols
export FM1_DNBOX_ABUF="$(awk '$NF=="abuf"{print $1;exit}' symbols)"
test -n "$FM1_DNBOX_ABUF"
export FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DUMPRAM="$PWD/ram" FM1_DNBOX_PCM="$PWD/pcm.raw"
export FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^'
export FM1_USB_SEND='4400:913058;4400:923058;4403:913458;4403:923458;4406:913758;4406:923758;4409:913b58;4409:923b58;4412:913e58;4412:923e58;4415:914158;4415:924158'
export LD_LIBRARY_PATH="$d/alsa/lib:${LD_LIBRARY_PATH:-}"
"$d/emu/target/release/fm1-live" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 8500 --usb --lcd-only > run.log 2>&1
sha256sum -c original.sha
