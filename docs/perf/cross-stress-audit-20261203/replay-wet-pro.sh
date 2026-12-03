#!/bin/bash
# Exact forward #655/#460 Pro diagnostic, no device access or writes.
set -eu
src=$(realpath "$1")
elf=$(realpath "$2")
runner=$(realpath "$3")
out=$(realpath -m "$4")
mkdir "$out"
cd "$out"
echo 'bc13943e94145870ddd65bcbee9bde432dd5d14ebed3ad3e85dfb7418d96ac9f  '"$src/run.fwsc" | sha256sum -c -
echo 'dfa9301eb11cfa9e8d6d36d298f2f576bc19fb8f9994ede04add531046ad2a16  '"$src/flash.bin" | sha256sum -c -
echo 'a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a  '"$elf" | sha256sum -c -
echo '4e7f62ad54bdcacf4dbdd4d8384de1c47350565043f39f64b0640bf59ac1277b  '"$runner" | sha256sum -c -
abuf=$("${DNBOX_NM:?}" -nS "$elf" | awk '$NF=="abuf"{print $1}')
test -n "$abuf"
cp "$src/flash.bin" flash.bin
sha256sum "$src/run.fwsc" "$src/flash.bin" "$elf" "$runner" > inputs.sha
usb=""; sent=0
for pair in 3058 3458 3758 3b58 3e58 4158; do
  t=$((4405+3*sent)); sent=$((sent+1))
  usb="${usb:+$usb;}$t:91$pair;$t:92$pair"
done
env FM1_STRICT=1 FM1_NO_SKIP=1 FM1_BENCH_KEYS='3555:SEQ PLAY,3605:SEQ PLAY^' FM1_USB_SEND="$usb" \
  FM1_DUMPRAM="$out/ram.bin" FM1_DNBOX_PCM="$out/dac.s16le" FM1_DNBOX_DMA_TRACE="$out/dma.jsonl" \
  FM1_DNBOX_ABUF="$abuf" "$runner" --fwsc "$src/run.fwsc" --flash flash.bin --mhz 360 \
  --shot 24000 --usb --lcd-only >run.log 2>&1
