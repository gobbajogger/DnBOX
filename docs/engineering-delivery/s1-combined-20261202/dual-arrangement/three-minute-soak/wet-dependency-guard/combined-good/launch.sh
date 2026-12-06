#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
nm=$1 mode=$2 order=$3
build="$d/base/build/native-cost"
case "$mode" in osc|wet|both) build="$d/stacked/build/native-$mode";; esac
case "$mode" in compact|cold|place) build="$d/$mode/build/native-$mode";; esac
out="$d/runs/$mode-$order"
mkdir -p "$d/runs"
python3 -B "$d/fixture/stage.py" "$build/x0x-smk37.fwsc" "$d/fixture/$order.objects" "$out" > "$out.stage" 2>&1
cd "$out"
sha256sum flash.bin > original.sha
"$nm" "$build/smk37/x0x.elf" > symbols
export FM1_DNBOX_ABUF="$(awk '$NF=="abuf"{print $1;exit}' symbols)"
dbg="$(awk '$NF=="x0x_dbg"{print $1;exit}' symbols)"
hot="$(awk '$NF=="s1_hot_delta"{print $1;exit}' symbols)"
guard="$(awk '$NF=="eng_guard_count"{print $1;exit}' symbols)"
xruns="$(awk '$NF=="audio_xruns"{print $1;exit}' symbols)"
test -n "$FM1_DNBOX_ABUF" && test -n "$dbg" && test -n "$hot"
if [[ $mode == stage ]]; then
 export FM1_DNBOX_STAGE_WORDS="$(printf '%x:4,%x:4,%x:4,%x:4,%x:4,%x:4' "$((16#$dbg+16))" "$((16#$dbg+4))" "$((16#$dbg+32))" "$((16#$hot))" "$((16#$guard))" "$((16#$xruns))")"
elif [[ $mode == cost ]]; then
 export FM1_DNBOX_OP_COST="${4:?requires exact callback bracket}"
fi
export FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DUMPRAM="$PWD/ram" FM1_DNBOX_PCM="$PWD/pcm.raw"
export FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^'
export FM1_USB_SEND='4400:913058;4400:923058;4403:913458;4403:923458;4406:913758;4406:923758;4409:913b58;4409:923b58;4412:913e58;4412:923e58;4415:914158;4415:924158'
emu="$d/emu/target/release/fm1-live"
export LD_LIBRARY_PATH="$d/alsa/lib:${LD_LIBRARY_PATH:-}"
"$emu" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 8500 --usb --lcd-only > run.log 2>&1
sha256sum -c original.sha
