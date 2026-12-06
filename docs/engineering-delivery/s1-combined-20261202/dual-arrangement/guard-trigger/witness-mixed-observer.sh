#!/bin/bash
set -eu
root=$(cd "$(dirname "$0")" && pwd)
cfg="$1" model="$2" case="$3" ms="${4:-8500}" phase="${5:-0}"
src="$root/$cfg-$model-$case"
out="$src/${REPLAY_VARIANT:-witness}-$phase-$ms"
mkdir -p "$out/work"
cp "$src/flash.bin" "$out"
cd "$out"
tag=smk37; [ "$model" != elite ] || tag=smk37-elite
elf="$root/$cfg/build/nightly-direct-$model/$tag/x0x.elf"
nm="${JIELI_TOOLCHAIN:?set JIELI_TOOLCHAIN to the pinned toolchain}/pi32v2/bin/nm"
abuf=$("$nm" -nS "$elf" | awk '$NF=="abuf"{print $1}')
key="$((3550+phase)):SEQ PLAY,$((3600+phase)):SEQ PLAY^"
usb=""; sent=0
for pair in 3058 3458 3758 3b58 3e58 4158; do
  time=$((4400+phase+3*sent))
  sent=$((sent+1)); if [[ "$case" = *-six ]] && [ "$sent" -gt 3 ]; then break; fi
  if [[ "$case" != pchi-* ]]; then usb="${usb:+$usb;}$time:91$pair"; fi
  if [[ "$case" != *-chi ]]; then usb="${usb:+$usb;}$time:92$pair"; fi
done
if [ "$case" = idle-dual ]; then key=""; usb=""; fi
env FM1_STRICT=1 FM1_NO_SKIP=1 FM1_BENCH_KEYS="$key" FM1_USB_SEND="$usb" FM1_DUMPRAM="$PWD/ram.bin" FM1_DNBOX_PCM="$PWD/dac.s16le" FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DNBOX_ABUF="$abuf" "${DNBOX_FM1_LIVE:-$root/emu/target/release/fm1-live}" --fwsc "$src/run.fwsc" --flash flash.bin --mhz 360 --shot "$ms" --usb --lcd-only >run.log 2>&1
