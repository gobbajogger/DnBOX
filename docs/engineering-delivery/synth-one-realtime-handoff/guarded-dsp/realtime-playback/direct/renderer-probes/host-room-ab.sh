#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-only
# Call from a patched firmware checkout. Build one arm from the known baseline.
set -euo pipefail
fixtures=$(cd -- "$(dirname -- "$0")" && pwd)
base=$(realpath "${1:?path to untouched s1c.c}")
flags=$(realpath "${2:?path to direct flags}")
gen=$(realpath "${3:?native generated headers}")
shift 3
out=$(mktemp -d)
trap 'rm -rf -- "$out"' EXIT
readarray -t arglines < "$flags"
# shellcheck disable=SC2206
extra=( ${arglines[*]} )
opts=(-O2 -std=c11 -DX0X_HOST -DDNBOX_S1_SKIP_FIXED=1
      -DDNBOX_S1_LAZY_PEER=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_SPLIT_START=2
      -DS1C_SPLIT_SPAN=256u -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1
      -ffp-contract=off -fno-fast-math -ffunction-sections -fdata-sections
      -Ifirmware/src -Ifirmware/src/dsp -Ifirmware/src/dsp/s1c -Ifirmware/src/app -I"$gen" "${extra[@]}")
cc "${opts[@]}" -c "$base" -o "$out/base.o"
cc "${opts[@]}" "$@" -c "${CANDIDATE_SOURCE:-firmware/src/dsp/s1c/s1c.c}" -o "$out/test.o"
nm -g --defined-only "$out/test.o" | awk 'NF==3 {print $3,"tile_"$3}' > "$out/rename.txt"
objcopy --redefine-syms "$out/rename.txt" "$out/test.o"
cc "${opts[@]}" "$fixtures/room-platform-test.c" "$out/base.o" "$out/test.o" \
    "$fixtures/host-platform.c" firmware/src/app/s1c_part.c \
    firmware/src/dsp/s1c/{s1u,s1c_front}.c firmware/src/dsp/s1pack/s1pack.c \
    -lm -Wl,--gc-sections -o "$out/check"
"$out/check"
