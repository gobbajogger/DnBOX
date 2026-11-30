#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
out=${1:-build/host/synthone-mod-wheel}
mkdir -p "$out"
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
awk '/^static void smk_wheels\(void\)/{on=1} on{print} on && /^}/{exit}' firmware/src/app/main_fm1.c > "$out/smk_wheels.inc"
sh host/build_host.sh --generate-only > "$out/assets.log" 2>&1
. tests/host/original_build.sh
${CC:-cc} -std=c11 -O1 -g -DX0X_HOST -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -D_POSIX_C_SOURCE=200809L \
    -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen -I"$out" \
    $ORIGINAL_FLAGS ${SAN_FLAGS:-} tests/host/synthone_mod_wheel_test.c $ORIGINAL_SOURCES \
    -Wl,--wrap=s1_part_mod -lm -o "$out/test"
"$out/test" 0
"$out/test" 1
