#!/bin/bash
set -euo pipefail
d=$(realpath "${DNBOX_LAB:?Set DNBOX_LAB to the prepared replay lab}")
build=$(realpath "$1")
order=$2
id=$3
out="$d/measure/$id-$order"
mkdir -p "$d/measure"
[[ ! -e "$out" ]]
test -s "$build/x0x-smk37.fwsc" && test -s "$build/smk37/x0x.elf"
DNBOX_STAGE_NATIVE=1 python3 -B "$d/fixture/stage.py" "$build/x0x-smk37.fwsc" "$d/fixture/$order.objects" "$out" > "$out.stage" 2>&1
cd "$out"; mkdir -p work; sha256sum flash.bin > original.sha
"$d/dropin/pi32v2/bin/nm" "$build/smk37/x0x.elf" > symbols
export FM1_DNBOX_ABUF="$(awk '$NF=="abuf"{print $1;exit}' symbols)"
test -n "$FM1_DNBOX_ABUF"
cp "${DNBOX_PLAN:-$d/fixture/plan.json}" plan.json
test "$(jq '.events|length' plan.json)" = 256
test "$(jq -c '.window_ms' plan.json)" = '[4500,64500]'
export FM1_STRICT=1 FM1_NO_SKIP=1 FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DUMPRAM="$PWD/ram" FM1_DNBOX_PCM="$PWD/pcm.raw"
export FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^'
jq -r '.events|map((.[0]|tostring)+":"+. [1])|join(";")' plan.json > tape.txt
echo "${DNBOX_TAPE_SHA:?pinned tape identity}  tape.txt" |sha256sum -c
export FM1_USB_SEND="$(cat tape.txt)"
export LD_LIBRARY_PATH="$d/alsa/lib:${LD_LIBRARY_PATH:-}"
{ time "$d/emu/target/release/fm1-live" --fwsc run.fwsc --flash flash.bin --mhz 360 --shot 64500 --usb --lcd-only; } > run.log 2>&1
sha256sum -c original.sha
python3 -B "$d/fixture/score-placement-minute.py" "$out" > "$out.json"
jq '{peak_us,active_scored,active_failed,xruns,guard}' "$out.json"

