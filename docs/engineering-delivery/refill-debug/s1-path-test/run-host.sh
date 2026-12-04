#!/usr/bin/env bash
set -euo pipefail
root=$(realpath "${1:?firmware source}")
pack=$(realpath "${2:?pinned factory pack}")
flags=$(realpath "${3:?target diagnostic build flags}")
out=$(realpath -m "${4:?fresh output directory}")
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$out"
test ! -e "$out/stress"
cd "$root"
mapfile -t defs < <(tr '[:space:]' '\n' <"$flags" | grep '^-D')
cov=(); if [[ ${S1_TEST_COVERAGE:-0} == 1 ]]; then cov+=(--coverage); fi
"${CC:-cc}" "${cov[@]}" -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections \
  -DX0X_HOST=1 -DX0X_S1C=1 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_LAZY_PEER=1 \
  -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_SPLIT_START=2 -DS1C_SPLIT_SPAN=256u \
  "${defs[@]}" -I firmware/src "$here/stress_patch.c" firmware/src/app/s1c_part.c \
  firmware/src/dsp/s1pack/s1pack.c firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c \
  -Wl,--gc-sections -lm -o "$out/stress"
"$out/stress" "$pack" | tee "$out/stress.log"
