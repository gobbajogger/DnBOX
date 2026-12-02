#!/bin/sh
# tape-probe.sh OUT TAPE(0|1)  : builds the probe against /workspace/fw-ux (no writes to the tree but build/gen assets)
set -eu
OUT=$1; TAPE=$2; UISRC=${3:-}; mkdir -p "$OUT"
cd /workspace/fw-ux
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_HOST_LOAD=0
awk '/^static void smk_wheels\(void\)/{on=1} on{print} on && /^}/{exit}' firmware/src/app/main_fm1.c > "$OUT/smk_wheels.inc"
sh host/build_host.sh --generate-only > "$OUT/assets.log" 2>&1
. tests/host/original_build.sh
UF=""; [ -n "$UISRC" ] && UF="-DX0X_HOST_UI_SOURCE=\"$UISRC\""; TF=""; [ "$TAPE" = 1 ] && TF="-DX0X_UI_SMALL_CANVAS=1 -DX0X_CANVAS_TAPE=1 -DX0X_CANVAS_TAPE_FINAL=1 -DDNBOX_UI_TAPE_THIN_RASTER=1 -DDNBOX_UI_TAPE_DMA_OVERLAY=1"
${CC:-cc} -O1 -g -ffp-contract=off -std=c99 -w \
 -DX0X_HOST -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -DX0X_BASS_PUBLISH_TEST=1 \
 -DX0X_SMK_CAPTIONS=1 -DX0X_BASS_PRESET_PREVIEW=1 -DX0X_BASS_TAGGED_SOUND=1 $TF $UF \
 -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen -I"$OUT" -Itests/host \
 /workspace/fw-ux-runs/fix-onego/impl-check/src/tape-probe.c $ORIGINAL_FLAGS $ORIGINAL_SOURCES -lm -o "$OUT/test" > "$OUT/compile.log" 2>&1
echo built
