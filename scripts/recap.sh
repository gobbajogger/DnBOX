#!/bin/sh
set -u
FW=/workspace/fw-ux
B=/workspace/fw-ux-runs/fix-onego
R=$B/recap
mkdir -p "$R"
cd "$FW" || exit 1
s1c() {
  export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
  export X0X_HOST_DEFS="-DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1"
}
run() {
  name=$1; file=$2; out=$3; shift 3
  mkdir -p "$out"
  echo "BEGIN $name $(date +%T)" >> "$R/recap.log"
  env -u SMC_UI_LIGHT "$@" \
    SMC_UI_TEST_FILE="$file" SMC_UI_OUT="$out" \
    sh tests/host/smc_ui_test.sh > "$out/run.log" 2>&1
  rc=$?
  echo "END $name rc=$rc $(date +%T)" >> "$R/recap.log"
  tail -3 "$out/run.log" >> "$R/recap.log"
  return $rc
}

s1c

run walk-dark $B/tests/ui_geometry/capture.c $R/walk-dark || true
run walk-light $B/tests/ui_geometry/capture.c $R/walk-light SMC_UI_LIGHT=1 || true
run rest_light $B/tests/ui_inventory/rest_light.c $R/rest_light || true
run look2 $B/tests/ui_inventory/fwux_look2.c $R/look2 || true
run smc1 $B/tests/host/fwux_smc1.c $R/smc || true
run hdr $B/tests/ui_inventory/hdr_light.c $R/hdr || true
run brk $B/tests/ui_inventory/break_routes.c $R/brk || true
run brk-light $B/tests/ui_inventory/break_routes_light.c $R/brk-light || true
run seqhelp $B/tests/ui_inventory/seq_help_s1c.c $R/seqhelp || true

# CK and clip, new OUT, do not overwrite looked
cd "$FW"
OUT=$R/ck
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
export OUT
echo "BEGIN ck $(date +%T)" >> "$R/recap.log"
SRC=firmware/src sh tests/host/smk_clip_knob_test.sh --extract-only > "$OUT/extract.log" 2>&1
python3 tools/gen_font.py "$OUT/felucca_font.h" >> "$OUT/extract.log" 2>&1
python3 tests/host/prepare_clip_keys_render.py "$OUT" >> "$OUT/extract.log" 2>&1
python3 - << 'PY'
from pathlib import Path
p=Path("/workspace/fw-ux-runs/fix-onego/recap/ck/actual-clip-key-host.inc")
t=p.read_text()
if not t.startswith("#ifndef UI_DRAW"):
    pre='''#ifndef UI_DRAW
#define UI_DRAW
#endif
static int part_at(int position);
static const char *part_display(int part);
'''
    p.write_text(pre+t)
print("inc", p.exists(), "endif", p.read_text().count("#endif"))
PY
# copy the looked test, point includes at $OUT
cp /workspace/fw-ux-runs/pass3/look-onego/ck-light/ui_clip_keys_render_test.c "$OUT/ui_clip_keys_render_test.c"
${CC:-cc} '-DSMK_MODEL="SMK-37 Pro"' -std=gnu99 -O1 -Ifirmware/src -Ifirmware/src/app -Ifirmware/hal -I"$OUT" \
  "$OUT/ui_clip_keys_render_test.c" firmware/src/app/smk_clip_arp_share.c -lm -o "$OUT/render" >> "$OUT/cc.log" 2>&1
echo "ck cc rc=$?" >> "$R/recap.log"
(cd "$OUT" && ./render) >> "$OUT/run.log" 2>&1
echo "END ck rc=$? $(date +%T)" >> "$R/recap.log"

# clip grid of THIS tree
mkdir -p "$R/clip" "$R/clip-grid"
python3 - "$R/clip" <<'PY'
import pathlib,sys
out=pathlib.Path(sys.argv[1]);p=pathlib.Path("/workspace/fw-ux/firmware/src/app/main_fm1.c");src=p.read_text()
anchor="uint8_t smk_clip_lcd_draw(uint32_t w, uint32_t h)"
assert src.count(anchor)==1
start=src.index(anchor);a=src.index("{",start);depth=1;b=a+1
while depth:
    depth+=(src[b]=="{")-(src[b]=="}");b+=1
(out/"actual_clip_grid.inc").write_text(src[start:b]+"\n")
print("extracted", b-start)
PY
cp "$R/clip/actual_clip_grid.inc" "$R/clip-grid/"
cp "$R/clip/actual_clip_grid.inc" "$B/tests/host/"
run clip-pal5 $B/tests/host/clip_pal5.c $R/clip || true
run clip-grid $FW/tests/host/ui_clip_grid_render_test.c $R/clip-grid || true
echo ALLDONE >> "$R/recap.log"
