#!/bin/sh
# recap9 (from recap8-capture.sh; CK done separately, see recap9 ck dirs; test binaries not copied into out dirs to save /dev/shm): same set as recap/recap2 on the current uncommitted tree. Outputs on /dev/shm (inodes), binaries in a tiny /workspace dir.
set -u
FW=/workspace/fw-ux
B=/workspace/fw-ux-runs/fix-onego
BIN=$B/recap9-bin
D=/dev/shm/fwux-recap9
LOG=$D/recap.log
mkdir -p "$D" "$BIN"
cd "$FW" || exit 1
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
export X0X_HOST_DEFS="-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1"
run() {
  name=$1; file=$2; sub=$3; shift 3
  out=$D/$sub; mkdir -p "$out"
  [ -n "${PREINC:-}" ] && cp "$PREINC" "$out/"
  echo "BEGIN $name $(date +%T)" >> "$LOG"
  (
    unset SMC_UI_LIGHT
    for kv in "$@"; do export "$kv"; done
    set -eu
    awk '/^static const char CK_FLD_N\[\] = /{print}
     /^static uint32_t ck_page_on\(void\)$/ || /^int smk_ck_smc_(turn|nav)\(/{on=1}
     on{print} on && /^}/{on=0}' firmware/src/app/main_fm1.c > "$out/clip_smc.inc"
    test -s "$out/clip_smc.inc"
    sh host/build_host.sh --generate-only > "$out/generate.log" 2>&1 || { cat "$out/generate.log"; exit 1; }
    . tests/host/original_build.sh
    U=$ORIGINAL_SOURCES
    cc -O1 -g -ffp-contract=off -std=c99 -Wall -Wextra -Wno-unused-function -Wno-unused-parameter \
      -DX0X_HOST -D_POSIX_C_SOURCE=200809L ${X0X_HOST_DEFS:-} \
      -DSMC_SOURCE_FILE=\"$PWD/firmware/src/app/smc_mixer.c\" -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen -I"$out" \
      "$file" $ORIGINAL_FLAGS $U -lm -o "$BIN/test"
    SMC_UI_SHOTS="$out" "$BIN/test"
  ) > "$out/run.log" 2>&1
  echo "END $name rc=$? $(date +%T) pngs=$(find "$out" -name '*.png' | wc -l) ifree=$(df -i / | awk 'NR==2{print $4}')" >> "$LOG"
  tail -2 "$out/run.log" >> "$LOG"
}
[ -n "${ONLY:-}" ] && { eval "$ONLY"; exit; }
run walk-dark tests/host/ui_screen_walk.c walk-dark
run walk-light tests/host/ui_screen_walk.c walk-light SMC_UI_LIGHT=1
run rest_light $B/tests/ui_inventory/rest_light.c rest_light
run look2 $B/tests/ui_inventory/fwux_look2.c look2
run smc1 $B/tests/host/fwux_smc1.c smc
run hdr $B/tests/ui_inventory/hdr_light.c hdr
run brk $FW/tests/ui_inventory/break_routes.c brk
run brk-light $B/impl-check/src/brk9-light.c brk-light
run seqhelp $B/tests/ui_inventory/seq_help_s1c.c seqhelp
run readout $B/impl-check/src/paint-readout.c readout
run mixsel $B/impl-check/src/paint-mixsel.c mixsel
run brkdirect $FW/tests/host/ui_break_direct_select_test.c brkdirect
run s1route $B/impl-check/src/paint-s1route.c s1route
run hdrpads $B/impl-check/src/paint-hdrpads.c hdrpads
PREINC=$B/tests/host/actual_clip_grid.inc run clip-pal5 $B/tests/host/clip_pal5.c clip
PREINC=$B/tests/host/actual_clip_grid.inc run clip-grid $FW/tests/host/ui_clip_grid_render_test.c clip-grid
# TAPE pass (re-run): wrappers add the repo's cv_commit_rect shim (as tests/host/ui_playback_raster_test.c) so smc_ui_test.c compiles on the tape path.
T=$B/impl-check/src/tape
export X0X_HOST_DEFS="$X0X_HOST_DEFS -DX0X_UI_SMALL_CANVAS=1 -DX0X_CANVAS_TAPE=1 -DX0X_CANVAS_TAPE_FINAL=1 -DDNBOX_UI_TAPE_THIN_RASTER=1 -DDNBOX_UI_TAPE_DMA_OVERLAY=1"
echo "TAPE2 X0X_HOST_DEFS=$X0X_HOST_DEFS" >> "$LOG"
run tape-walk-dark $T/walk.c tape/walk-dark
run tape-walk-light $T/walk.c tape/walk-light SMC_UI_LIGHT=1
run tape-rest_light $T/rest_light.c tape/rest_light
run tape-look2 $T/look2.c tape/look2
run tape-smc1 $T/smc1.c tape/smc
run tape-hdr $T/hdr.c tape/hdr
run tape-brk $T/brk9.c tape/brk
run tape-brk-light $T/brk9_light.c tape/brk-light
run tape-seqhelp $T/seqhelp.c tape/seqhelp
run tape-readout $T/readout.c tape/readout
run tape-mixsel $T/mixsel.c tape/mixsel
run tape-brkdirect $T/brkdirect.c tape/brkdirect
run tape-s1route $T/s1route.c tape/s1route
run tape-hdrpads $T/hdrpads.c tape/hdrpads
PREINC=$B/tests/host/actual_clip_grid.inc run tape-clip-pal5 $T/clip_pal5.c tape/clip
PREINC=$B/tests/host/actual_clip_grid.inc run tape-clip-grid $T/clip_grid.c tape/clip-grid
echo TAPEDONE >> "$LOG"
echo ALLDONE >> "$LOG"
