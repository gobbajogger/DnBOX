#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
base=$1; cand=$2; pack=$3; out=$4
mkdir -p "$out"
run() (
 cd "$1"; shift; name=$1; shift
 cc -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections \
   -DX0X_HOST=1 -DX0X_S1C=1 -DDNBOX_S1_906_BREAK1_SIZE=0x10000u -DDNBOX_S1_906_BREAK2_SIZE=0xD000u \
   -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_LAZY_PEER=1 -DDNBOX_S1_SPLIT_START=2 -DS1C_SPLIT_SPAN=256u \
   $(cat "$d/generic-outline-flags.txt") "$@" \
   -Ifirmware/src -include firmware/src/dsp/s1c/s1c_config.h "$d/check-with-coverage.c" \
   firmware/src/app/s1c_part.c firmware/src/dsp/s1pack/s1pack.c firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c \
   -Wl,--gc-sections -lm -o "$out/$name"
 "$out/$name" "$pack" /dev/stdout 2>"$out/$name.log" | sha256sum >"$out/$name.sha"
)
for edits in 0 1; do
 run "$base" "base-$edits" -DDNBOX_TEST_S1_DIRECTED_LIVE_EDITS="$edits" &
 a=$!
 run "$cand" "candidate-$edits" -DDNBOX_TEST_S1_DIRECTED_LIVE_EDITS="$edits" -DDNBOX_DIAG_S1_EXACT_CRUSH_CLOCK=1 &
 b=$!
 wait "$a"; wait "$b"
 cmp "$out/base-$edits.sha" "$out/candidate-$edits.sha"
 cat "$out/candidate-$edits.sha"
done
