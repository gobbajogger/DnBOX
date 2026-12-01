#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
OUT=${LANE_GAIN_OUT:-build/host/lane-gain-audio}
mkdir -p "$OUT"
sh host/build_host.sh --generate-only > "$OUT/generate.log" 2>&1 || { cat "$OUT/generate.log"; exit 1; }
. tests/host/original_build.sh
U=
for source in $ORIGINAL_SOURCES; do
    [ "$source" = firmware/src/app/engine.c ] || U="$U $source"
done
awk '/^static const char CK_FLD_N\[\] = /{print}
     /^static uint32_t ck_page_on\(void\)$/ || /^int smk_ck_smc_(turn|nav)\(/{on=1}
     on{print} on && /^}/{on=0}' firmware/src/app/main_fm1.c > "$OUT/clip_smc.inc"
FLAGS="-O1 -g -ffp-contract=off -std=c99 -Wall -Wextra -Wno-unused-function -Wno-unused-parameter -DX0X_HOST -D_POSIX_C_SOURCE=200809L"
${CC:-cc} $FLAGS $ORIGINAL_FLAGS ${X0X_HOST_DEFS:-} ${SAN_FLAGS:-} \
    -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen -I"$OUT" \
    -DLANE_GAIN_ENGINE_TEST -c tests/host/lane_gain_audio_test.c -o "$OUT/engine.o"
${CC:-cc} $FLAGS $ORIGINAL_FLAGS ${X0X_HOST_DEFS:-} ${SAN_FLAGS:-} \
    -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen -I"$OUT" \
    tests/host/lane_gain_audio_test.c "$OUT/engine.o" $U -lm -o "$OUT/test"
"$OUT/test"
