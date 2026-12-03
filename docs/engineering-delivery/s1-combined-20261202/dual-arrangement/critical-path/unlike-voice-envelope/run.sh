#!/bin/bash
set -eu
w=$(cd "$(dirname "$0")" && pwd)
case=${1:?p657-900-directpair or p867-900-directpair}; pct=${2:?0,20,30,40}; bin=${3:?isolated emulator executable}
bin=$(readlink -f "$bin")
ref=/tmp/dnperf/packed-room-frame-noise
case "$case" in
p657-900-directpair) nor=4d55620c539206a78063d27dcae9d13267b0958c33b107a6fa8c57082b2e4570;;
p867-900-directpair) nor=74137b4442e0cf41c694ae17a1dff8adeaf0e334af7c535e009431f150b47b3d;;
*) exit 2;;
esac
[[ "$pct" =~ ^(0|20|30|40)$ ]]
src="$ref-pro-$case"; elf="$ref/build/nightly-direct-pro/smk37/x0x.elf"
printf '%s\n' "bc13943e94145870ddd65bcbee9bde432dd5d14ebed3ad3e85dfb7418d96ac9f  $src/run.fwsc" \
 "a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a  $elf" "$nor  $src/flash.bin" | sha256sum -c
out="${UNLIKE_RUN_ROOT:-$w}/$case-pct$pct"; mkdir "$out"; mkdir "$out/work"
cp "$src/flash.bin" "$out/flash.bin"; cd "$out"
nm=/workspace/scratch/3a7051e761a0/prereqs/jieli-linux-toolchains-20260730.1/pi32v2/bin/nm
abuf=$("$nm" -nS "$elf" | awk '$NF=="abuf"{print $1}')
usb=""; sent=0
for pair in 3058 3458 3758 3b58 3e58 4158; do
  time=$((4400+3*sent)); sent=$((sent+1))
  usb="${usb:+$usb;}$time:91$pair;$time:92$pair"
done
env FM1_DNBOX_UNLIKE_ENVELOPE="$pct" FM1_STRICT=1 FM1_NO_SKIP=1 FM1_BENCH_KEYS='3550:SEQ PLAY,3600:SEQ PLAY^' FM1_USB_SEND="$usb" \
 FM1_DUMPRAM="$out/ram.bin" FM1_DNBOX_PCM="$out/dac.s16le" FM1_DNBOX_DMA_TRACE="$out/dma.jsonl" FM1_DNBOX_ABUF="$abuf" \
 "$bin" --fwsc "$src/run.fwsc" --flash flash.bin --mhz 360 --shot 8500 --usb --lcd-only >run.log 2>&1
cmp flash.bin "$src/flash.bin"
