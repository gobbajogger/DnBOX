#!/bin/bash
set -euo pipefail
WORK=${DNBOX_PROFILE_OUT:?choose a clean output directory}
D=${DNBOX_C3_BUILD:?root containing c3-stock-five-pro-stage and c3-stock-five-pro-replay}
EMU=${DNBOX_EMULATOR:?pinned fdd1504d fallback runner}
R="$D/c3-stock-five-pro-replay/shift0"
mkdir -p "$WORK"
WORK=$(realpath "$WORK")
cp "$D/c3-stock-five-pro-stage/seed.bin" "$WORK/nor.bin"
keys="$R/scene.keys"
usb=$(cat "$R/scene.usb")
pack="$D/c3-stock-five-pro-stage/bench.fwsc"
cd "$WORK"
mkdir -p work
env FM1_STRICT=1 FM1_NO_SKIP=1 FM1_BENCH_KEYS="@$keys" FM1_USB_SEND="$usb" \
  FM1_TPROF="$WORK/pc.txt,5900,6500" FM1_DNBOX_PCM="$WORK/pcm" FM1_DUMPRAM="$WORK/ram" \
  "$EMU" --fwsc "$pack" --mhz 360 --shot 8000 --usb --flash "$WORK/nor.bin" > "$WORK/run.log" 2>&1
cmp "$R/stereo.s16le" "$WORK/pcm"
cmp "$R/flash.bin" "$WORK/nor.bin"
