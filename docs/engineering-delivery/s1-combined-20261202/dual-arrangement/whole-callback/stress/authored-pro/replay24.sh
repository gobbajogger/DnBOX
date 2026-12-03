#!/bin/bash
set -euo pipefail
work="$(cd "$(dirname "$0")" && pwd)"
source /tmp/dnperf/env
ref="$R/packed-room-frame-noise-pro-p35-38-arptrial"
elf="$R/packed-room-frame-noise/build/nightly-direct-pro/smk37/x0x.elf"
test "$(sha256sum "$elf" | cut -d' ' -f1)" = a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a
test "$(sha256sum "$ref/run.fwsc" | cut -d' ' -f1)" = bc13943e94145870ddd65bcbee9bde432dd5d14ebed3ad3e85dfb7418d96ac9f
test "$(sha256sum "$ref/flash.bin" | cut -d' ' -f1)" = c7e05c9dbbafa0a0515f6eb94e67bbfc8ac92bf9acf7d95a7e41b1a149cdf3f0
abuf=$("$DNBOX_NM" -nS "$elf" | awk '$NF=="abuf"{print $1}')
test -n "$abuf"
key='3555:SEQ PLAY,3605:SEQ PLAY^'
usb=""; sent=0
for pair in 3058 3458 3758 3b58 3e58 4158; do
 time=$((4405+3*sent));sent=$((sent+1));usb="${usb:+$usb;}$time:91$pair;$time:92$pair"
done
run() (
 local mode="$1" out="$work/$1-5-24000" exe
 [[ "$(df -Pk "$work"|awk 'END{print $4}')" -ge 9216 ]] || { echo "below 9 MiB before $mode"; exit 2; }
 mkdir "$out";mkdir "$out/work";cp "$ref/flash.bin" "$out"
 cd "$out"
 unset FM1_DNBOX_ACCEPTED_ARP FM1_DNBOX_ACCEPTED_ARP_HALVES
 if [[ $mode == observer ]]; then
  exe="$work/bin/fm1-live"; export FM1_DNBOX_ACCEPTED_ARP=1 FM1_DNBOX_ACCEPTED_ARP_HALVES=380:1150
 else
  exe="$R/emu/target/release/fm1-live"
 fi
 env FM1_STRICT=1 FM1_NO_SKIP=1 FM1_BENCH_KEYS="$key" FM1_USB_SEND="$usb" FM1_DUMPRAM="$PWD/ram.bin" FM1_DNBOX_PCM="$PWD/dac.s16le" FM1_DNBOX_DMA_TRACE="$PWD/dma.jsonl" FM1_DNBOX_ABUF="$abuf" "$exe" --fwsc "$ref/run.fwsc" --flash flash.bin --mhz 360 --shot 24000 --usb --lcd-only >run.log 2>&1
 cmp "$ref/flash.bin" flash.bin
 grep -F 'flash: 0 erases / programs' run.log
 python3 -B "$R/matrix-next-156/strict_witness.py" dma.jsonl dac.s16le "0x$abuf" 24000 --scorer "$G/../fixture/dma_score.py" > score.json
 python3 -c 'import json; q=json.load(open("score.json")); print("Scored",q["dma_scored_halves"]); assert q["dma_scored_halves"] >=1950'
 sha256sum dac.s16le dma.jsonl flash.bin ram.bin > raw-sha.txt
)
archive() (
 cd "$1"
 for f in dma.jsonl dac.s16le ram.bin; do
  gzip -n -4 -c "$f" > "$f.gz"
  gzip -dc "$f.gz" |cmp -s "$f" -
  sha256sum "$f" "$f.gz" >> lossless-sha.txt
  rm -- "$f"
 done
)
run stock
archive "$work/stock-5-24000"
run observer
cmp "$work/stock-5-24000/raw-sha.txt" "$work/observer-5-24000/raw-sha.txt"
arc="$work/observer-5-24000"
python3 -B /tmp/dnbox-heavy-coverage-worker/stress-contract/authored.py progress "$arc/run.log" "$elf" 400 520 950 1070 > "$arc/accepted-progress.json"
archive "$arc"
