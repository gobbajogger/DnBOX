#!/bin/bash
set -eu
w=$(cd "$(dirname "$0")" && pwd)
root=/tmp/dnperf
model=${TWIN_MODEL:-pro}
tag=smk37; [ "$model" != elite ] || tag=smk37-elite
case=${2:-p827-827-directpair}
src="$root/packed-room-frame-noise-$model-$case"
out="$w/${TWIN_OUT_PREFIX:-}$model-$1-$case"
mkdir "$out"
mkdir "$out/work"
cp "$src/flash.bin" "$out"
cd "$out"
elf="$root/packed-room-frame-noise/build/nightly-direct-$model/$tag/x0x.elf"
nm=/workspace/scratch/3a7051e761a0/prereqs/jieli-linux-toolchains-20260730.1/pi32v2/bin/nm
abuf=$("$nm" -nS "$elf" | awk '$NF=="abuf"{print $1}')
key="$((3550+${TWIN_PHASE_MS:-0})):SEQ PLAY,$((3600+${TWIN_PHASE_MS:-0})):SEQ PLAY^"
usb=""; sent=0
for pair in 3058 3458 3758 3b58 3e58 4158; do
  time=$((4400+${TWIN_PHASE_MS:-0}+${TWIN_NOTE_SHIFT_MS:-0}+3*sent)); sent=$((sent+1))
  usb="${usb:+$usb;}$time:91$pair;$time:92$pair"
done
env FM1_TWIN_ORACLE="$1" FM1_STRICT=1 FM1_NO_SKIP=1 FM1_BENCH_KEYS="$key" FM1_USB_SEND="$usb" FM1_DUMPRAM="$PWD/ram.bin" FM1_DNBOX_PCM="$PWD/dac.s16le" FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DNBOX_ABUF="$abuf" "$w/fm1-live" --fwsc "$src/run.fwsc" --flash flash.bin --mhz 360 --shot "${3:-8500}" --usb --lcd-only >run.log 2>&1
