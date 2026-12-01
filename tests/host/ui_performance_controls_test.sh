#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Product engines and production thin-canvas rendering; outputs stay caller-selected.
set -eu
cd "$(dirname "$0")/../.."
OUT=${1:-build/ui-performance-controls}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
awk '/^static void smk_wheels\(void\)/{on=1} on{print} on && /^}/{exit}' firmware/src/app/main_fm1.c > "$OUT/smk_wheels.inc"
awk '/^static int smk__division_poll\(unsigned owner\)/{on=1} on{print} on && /^}/{exit}' firmware/hal/smk_input.h > "$OUT/smk_division_poll.inc"
sh host/build_host.sh --generate-only >"$OUT/assets.log" 2>&1
. tests/host/original_build.sh
# shellcheck disable=SC2086
${CC:-cc} -O1 -g -ffp-contract=off -std=c99 -Wall -Wextra -Wno-unused-function -Wno-unused-parameter ${SAN_FLAGS:-} \
 -DX0X_HOST -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -DX0X_BASS_PUBLISH_TEST=1 -DX0X_PAD_TEST=1 \
 -DX0X_SMK_CAPTIONS=1 -DX0X_UI_SMALL_CANVAS=1 -DX0X_CANVAS_TAPE=1 -DX0X_CANVAS_TAPE_FINAL=1 \
 -DDNBOX_UI_TAPE_THIN_RASTER=1 -DDNBOX_UI_TAPE_DMA_OVERLAY=1 ${X0X_HOST_DEFS:-} \
 -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen -I"$OUT" \
 tests/host/ui_performance_controls_test.c $ORIGINAL_FLAGS $ORIGINAL_SOURCES -lm -o "$OUT/test" >"$OUT/compile.log" 2>&1
"$OUT/test" "$OUT"
