#!/bin/bash
set -euo pipefail
work="$(cd "$(dirname "$0")" && pwd)"
source /tmp/dnperf/env
ref="$R/packed-room-frame-noise-pro-p35-38-arptrial"
elf="$R/packed-room-frame-noise/build/nightly-direct-pro/smk37/x0x.elf"
test "$(sha256sum "$elf" | cut -d' ' -f1)" = a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a
abuf=$("$DNBOX_NM" -nS "$elf" | awk '$NF=="abuf"{print $1}')
test -n "$abuf"
out="$work/observe0-8500"
mkdir "$out";mkdir "$out/work"; cp "$ref/flash.bin" "$out"
cd "$out"
key='3550:SEQ PLAY,3600:SEQ PLAY^'
usb=""; sent=0
for pair in 3058 3458 3758 3b58 3e58 4158; do
 time=$((4400+3*sent));sent=$((sent+1));usb="${usb:+$usb;}$time:91$pair;$time:92$pair"
done
env FM1_DNBOX_ACCEPTED_ARP=1 FM1_DNBOX_ACCEPTED_ARP_HALVES=340:570 FM1_STRICT=1 FM1_NO_SKIP=1 FM1_BENCH_KEYS="$key" FM1_USB_SEND="$usb" FM1_DUMPRAM="$PWD/ram.bin" FM1_DNBOX_PCM="$PWD/dac.s16le" FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DNBOX_ABUF="$abuf" "$work/bin/fm1-live" --fwsc "$ref/run.fwsc" --flash flash.bin --mhz 360 --shot 8500 --usb --lcd-only >run.log 2>&1
baseline="$ref/authored-divergent-control-0-8500"
for f in dac.s16le dma.jsonl flash.bin ram.bin; do
 if cmp -s "$baseline/$f" "$f"; then printf 'MATCH %s\n' "$f"; else printf 'MISMATCH %s\n' "$f"; fi
 sha256sum "$f"
done
