#!/bin/sh
# recap8: same set as recap/recap2 on the current uncommitted tree. Outputs on /dev/shm (inodes), binaries in a tiny /workspace dir.
set -u
FW=/workspace/fw-ux
B=/workspace/fw-ux-runs/fix-onego
BIN=$B/recap8-bin
D=/dev/shm/fwux-recap8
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
    cp "$BIN/test" "$out/test"
    SMC_UI_SHOTS="$out" "$BIN/test"
  ) > "$out/run.log" 2>&1
  echo "END $name rc=$? $(date +%T) pngs=$(find "$out" -name '*.png' | wc -l) ifree=$(df -i / | awk 'NR==2{print $4}')" >> "$LOG"
  tail -2 "$out/run.log" >> "$LOG"
}
run walk-dark tests/host/ui_screen_walk.c walk-dark
run walk-light tests/host/ui_screen_walk.c walk-light SMC_UI_LIGHT=1
run rest_light $B/tests/ui_inventory/rest_light.c rest_light
run look2 $B/tests/ui_inventory/fwux_look2.c look2
run smc1 $B/tests/host/fwux_smc1.c smc
run hdr $B/tests/ui_inventory/hdr_light.c hdr
run brk $B/tests/ui_inventory/break_routes.c brk
run brk-light $B/tests/ui_inventory/break_routes_light.c brk-light
run seqhelp $B/tests/ui_inventory/seq_help_s1c.c seqhelp
run readout $B/impl-check/src/paint-readout.c readout
run mixsel $B/impl-check/src/paint-mixsel.c mixsel
# CK
OUT=$D/ck; mkdir -p "$OUT"; export OUT
echo "BEGIN ck $(date +%T)" >> "$LOG"
SRC=firmware/src sh tests/host/smk_clip_knob_test.sh --extract-only > "$OUT/extract.log" 2>&1
python3 tools/gen_font.py "$OUT/felucca_font.h" >> "$OUT/extract.log" 2>&1
python3 tests/host/prepare_clip_keys_render.py "$OUT" >> "$OUT/extract.log" 2>&1
python3 - "$OUT/actual-clip-key-host.inc" <<'PY'
import sys
from pathlib import Path
p=Path(sys.argv[1]); t=p.read_text()
if not t.startswith("#ifndef UI_DRAW"):
    p.write_text('''#ifndef UI_DRAW
#define UI_DRAW
#endif
static int part_at(int position);
static const char *part_display(int part);
'''+t)
print("inc", p.exists(), "endif", p.read_text().count("#endif"))
PY
cp /workspace/fw-ux-runs/pass3/look-onego/ck-light/ui_clip_keys_render_test.c "$OUT/ui_clip_keys_render_test.c"
cc '-DSMK_MODEL="SMK-37 Pro"' -std=gnu99 -O1 -Ifirmware/src -Ifirmware/src/app -Ifirmware/hal -I"$OUT" \
  "$OUT/ui_clip_keys_render_test.c" firmware/src/app/smk_clip_arp_share.c -lm -o "$BIN/render" >> "$OUT/cc.log" 2>&1
echo "ck cc rc=$?" >> "$LOG"
cp "$BIN/render" "$OUT/render"
(cd "$OUT" && "$BIN/render") >> "$OUT/run.log" 2>&1
echo "END ck rc=$? $(date +%T)" >> "$LOG"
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
run tape-brk $T/brk.c tape/brk
run tape-brk-light $T/brk_light.c tape/brk-light
run tape-seqhelp $T/seqhelp.c tape/seqhelp
run tape-readout $T/readout.c tape/readout
run tape-mixsel $T/mixsel.c tape/mixsel
PREINC=$B/tests/host/actual_clip_grid.inc run tape-clip-pal5 $T/clip_pal5.c tape/clip
PREINC=$B/tests/host/actual_clip_grid.inc run tape-clip-grid $T/clip_grid.c tape/clip-grid
echo TAPEDONE >> "$LOG"
# TAPE ck attempt: same clip-keys renderer, product canvas defines added to its cc line (no source change)
OUT=$D/tape/ck; mkdir -p "$OUT"; export OUT
echo "BEGIN tape-ck $(date +%T)" >> "$LOG"
cp "$D/ck/"*.inc "$D/ck/felucca_font.h" "$OUT/" 2>/dev/null; cp -r "$D/ck/hal" "$D/ck/src" "$OUT/" 2>/dev/null
cp /workspace/fw-ux-runs/pass3/look-onego/ck-light/ui_clip_keys_render_test.c "$OUT/ui_clip_keys_render_test.c"
cc '-DSMK_MODEL="SMK-37 Pro"' -std=gnu99 -O1 -DX0X_UI_SMALL_CANVAS=1 -DX0X_CANVAS_TAPE=1 -DX0X_CANVAS_TAPE_FINAL=1 -DDNBOX_UI_TAPE_THIN_RASTER=1 -DDNBOX_UI_TAPE_DMA_OVERLAY=1 \
  -Ifirmware/src -Ifirmware/src/app -Ifirmware/hal -I"$OUT" \
  "$OUT/ui_clip_keys_render_test.c" firmware/src/app/smk_clip_arp_share.c -lm -o "$BIN/render-tape" > "$OUT/cc.log" 2>&1
echo "tape-ck cc rc=$?" >> "$LOG"
[ -x "$BIN/render-tape" ] && { cp "$BIN/render-tape" "$OUT/render"; (cd "$OUT" && "$BIN/render-tape") > "$OUT/run.log" 2>&1; echo "END tape-ck rc=$? $(date +%T)" >> "$LOG"; }
echo ALLDONE >> "$LOG"
