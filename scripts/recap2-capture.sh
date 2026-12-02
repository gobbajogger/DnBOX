#!/bin/sh
# recap2: same set as recap/ on the current (uncommitted fix) tree.
# Builds in a /workspace stage (exec), then moves each finished OUT to /dev/shm (inodes tight).
set -u
FW=/workspace/fw-ux
B=/workspace/fw-ux-runs/fix-onego
S=$B/recap2-stage
D=/dev/shm/fwux-recap2
LOG=$D/recap.log
mkdir -p "$D"
cd "$FW" || exit 1
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
export X0X_HOST_DEFS="-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1"
fin() { n=$1; mv "$S/$n" "$D/$n.tmp" && rm -rf "$D/$n" && mv "$D/$n.tmp" "$D/$n"; echo "MOVED $n pngs=$(find "$D/$n" -name '*.png' | wc -l) ifree=$(df -i / | awk 'NR==2{print $4}')" >> "$LOG"; }
run() {
  name=$1; file=$2; sub=$3; shift 3
  out=$S/$sub; mkdir -p "$out"
  [ -n "${PREINC:-}" ] && cp "$PREINC" "$out/"
  echo "BEGIN $name $(date +%T)" >> "$LOG"
  env -u SMC_UI_LIGHT "$@" SMC_UI_TEST_FILE="$file" SMC_UI_OUT="$out" \
    sh tests/host/smc_ui_test.sh > "$out/run.log" 2>&1
  echo "END $name rc=$? $(date +%T)" >> "$LOG"
  tail -2 "$out/run.log" >> "$LOG"
  fin "$sub"
}
mkdir -p "$S"
run walk-dark tests/host/ui_screen_walk.c walk-dark
run walk-light tests/host/ui_screen_walk.c walk-light SMC_UI_LIGHT=1
run rest_light $B/tests/ui_inventory/rest_light.c rest_light
run look2 $B/tests/ui_inventory/fwux_look2.c look2
run smc1 $B/tests/host/fwux_smc1.c smc
run hdr $B/tests/ui_inventory/hdr_light.c hdr
run brk $B/tests/ui_inventory/break_routes.c brk
run brk-light $B/tests/ui_inventory/break_routes_light.c brk-light
run seqhelp $B/tests/ui_inventory/seq_help_s1c.c seqhelp
# CK
OUT=$S/ck; mkdir -p "$OUT"; export OUT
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
${CC:-cc} '-DSMK_MODEL="SMK-37 Pro"' -std=gnu99 -O1 -Ifirmware/src -Ifirmware/src/app -Ifirmware/hal -I"$OUT" \
  "$OUT/ui_clip_keys_render_test.c" firmware/src/app/smk_clip_arp_share.c -lm -o "$OUT/render" >> "$OUT/cc.log" 2>&1
echo "ck cc rc=$?" >> "$LOG"
(cd "$OUT" && ./render) >> "$OUT/run.log" 2>&1
echo "END ck rc=$? $(date +%T)" >> "$LOG"
fin ck
# clip: main_fm1.c is clean vs HEAD; reuse the identical extracted grid inc (anchor occurs twice, extractor asserts 1)
PREINC=$B/tests/host/actual_clip_grid.inc run clip-pal5 $B/tests/host/clip_pal5.c clip
PREINC=$B/tests/host/actual_clip_grid.inc run clip-grid $FW/tests/host/ui_clip_grid_render_test.c clip-grid
rmdir "$S"
echo ALLDONE >> "$LOG"
