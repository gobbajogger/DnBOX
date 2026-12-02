#!/bin/sh
set -u
FW=/workspace/fw-ux
B=/workspace/fw-ux-runs/fix-onego
R=$B/recap
cd "$FW" || exit 1
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
export X0X_HOST_DEFS="-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1"
run() {
  name=$1; file=$2; out=$3; shift 3
  mkdir -p "$out"
  echo "BEGIN $name $(date +%T)" >> "$R/recap2.log"
  env -u SMC_UI_LIGHT "$@" \
    SMC_UI_TEST_FILE="$file" SMC_UI_OUT="$out" \
    sh tests/host/smc_ui_test.sh > "$out/run.log" 2>&1
  rc=$?
  echo "END $name rc=$rc $(date +%T)" >> "$R/recap2.log"
  tail -2 "$out/run.log" >> "$R/recap2.log"
}
run walk-dark $B/tests/ui_geometry/capture.c $R/walk-dark
run walk-light $B/tests/ui_geometry/capture.c $R/walk-light SMC_UI_LIGHT=1
run clip-pal5 $B/tests/host/clip_pal5.c $R/clip
run clip-grid $FW/tests/host/ui_clip_grid_render_test.c $R/clip-grid
echo ALLDONE >> "$R/recap2.log"
