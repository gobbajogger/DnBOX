#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
f="$d/fixture"
run() (
 cd "$1"; name="$2-$3"; edits=$3; observe=$4
 cc -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections -DX0X_HOST=1 -DX0X_S1C=1   -DDNBOX_S1_906_BREAK1_SIZE=0x10000u -DDNBOX_S1_906_BREAK2_SIZE=0xD000u -DDNBOX_S1_SKIP_FIXED=1   -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_LAZY_PEER=1 -DDNBOX_S1_SPLIT_START=2 -DS1C_SPLIT_SPAN=256u   $(cat "$f/generic-outline-flags.txt") -DDNBOX_TEST_S1_DIRECTED_LIVE_EDITS="$edits" -DDNBOX_OBSERVE_RESTORED_EDGE="$observe"   -Ifirmware/src -include firmware/src/dsp/s1c/s1c_config.h "$f/check-intedge.c"   firmware/src/app/s1c_part.c firmware/src/dsp/s1pack/s1pack.c firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c -Wl,--gc-sections -lm -o "$d/intedge-proof/$name"
 "$d/intedge-proof/$name" "$f/s1-906.pack" /dev/stdout 2>"$d/intedge-proof/$name.log" | sha256sum >"$d/intedge-proof/$name.sha"
)
for e in 0 1; do
 run "$d/host-control" old "$e" 0 & a=$!
 run "$d/base" restored "$e" 1 & b=$!
 wait "$a";wait "$b"
 cmp "$d/intedge-proof/"{old,restored}-"$e.sha"
 cat "$d/intedge-proof/restored-$e.sha"
done
