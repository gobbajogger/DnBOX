#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
base=/tmp/dnperf/packed-room-frame-noise
bin="$(realpath ../prereqs/toolchain/pi32v2/bin)"
tmp=$(mktemp -d "$PWD/.obj.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
"$bin/cc" -mcpu=r3 -mfprev1 -O2 -fno-fast-math -ffp-contract=off -fno-unroll-loops \
  -ffunction-sections -fdata-sections -fno-builtin -DDNBOX_DIAG_FMAC=1 \
  -I"$base/firmware/hal" -I"$base/firmware/src" -idirafter "$bin/../include" \
  -c ladder_probe.c -o "$tmp/ladder.o"
"$bin/nm" -nS "$tmp/ladder.o"
"$bin/objdump" -d --mcpu=r3 "$tmp/ladder.o"
