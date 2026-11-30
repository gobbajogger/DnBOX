#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
out=${1:-build/host/synthone-mod-law}
mkdir -p "$out"
for unit in s1c s1u s1c_front; do
    ${CC:-cc} -std=c11 -O1 -ffunction-sections -fdata-sections -DX0X_HOST -DX0X_S1C=1 \
        -fno-fast-math -ffp-contract=off ${SAN_FLAGS:-} -c "firmware/src/dsp/s1c/$unit.c" -o "$out/$unit.o"
done
${CXX:-c++} -std=c++11 -O1 -DX0X_HOST -DX0X_S1C=1 -fno-fast-math -ffp-contract=off ${SAN_FLAGS:-} \
    tests/host/synthone_mod_law_test.cpp "$out/s1c.o" "$out/s1u.o" "$out/s1c_front.o" \
    -Wl,--gc-sections -lm -o "$out/test"
"$out/test"
