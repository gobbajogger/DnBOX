#!/bin/sh
# Real direct Synth One UI through the production small-canvas/tape/thin/DMA path.
# Separate deterministic cached/forced runs; no native build or device I/O.
set -eu
cd "$(dirname "$0")/../.."
OUT=${S1_TAPE_OUT:-build/host/ui-synthone-tape}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 X0X_HOST_LOAD=0
python3 - "$OUT" <<'PY'
from pathlib import Path
import sys
out=Path(sys.argv[1])
(out/'ui.c').write_bytes(Path('firmware/src/app/ui.c').read_bytes())
header=Path('firmware/src/app/canvas_tape_replay.h').read_text()
start=header.index('static uint32_t cv_tape_commands_hash(')
end=header.index('\nstatic void cv_tape_hash_slice',start)
segment=header[start:end]
assert segment.count('return hash;')==1
segment=segment.replace('return hash;', 'return review_stale_commands ? 0x12345678u : hash;')
(out/'instrumented_canvas_tape_replay.h').write_text(header[:start]+segment+header[end:])
(out/'canvas_tape_replay.h').write_text('''static void counted_raster_begin(uint32_t width,uint32_t rows,uint16_t bg)
{ review_raster_rows+=rows; cv_begin(width,rows,bg); }
#define cv_begin counted_raster_begin
#include "instrumented_canvas_tape_replay.h"
#undef cv_begin
''')
PY
awk '/^static void smk_wheels\(void\)/{on=1} on{print} on && /^}/{exit}' firmware/src/app/main_fm1.c > "$OUT/smk_wheels.inc"
sh host/build_host.sh --generate-only > "$OUT/assets.log" 2>&1
. tests/host/original_build.sh
# shellcheck disable=SC2086
${CC:-cc} -O1 -g -ffp-contract=off -std=c99 -Wall -Wextra -Wno-unused-function -Wno-unused-parameter ${SAN_FLAGS:-} \
 -DX0X_HOST -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -DX0X_BASS_PUBLISH_TEST=1 \
 -DX0X_SMK_CAPTIONS=1 -DX0X_BASS_PRESET_PREVIEW=1 -DX0X_BASS_TAGGED_SOUND=1 \
 -DX0X_UI_SMALL_CANVAS=1 -DX0X_CANVAS_TAPE=1 -DX0X_CANVAS_TAPE_FINAL=1 \
 -DDNBOX_UI_TAPE_THIN_RASTER=1 -DDNBOX_UI_TAPE_DMA_OVERLAY=1 \
 -DX0X_HOST_UI_SOURCE=\"$OUT/ui.c\" \
 -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen -I"$OUT" \
 tests/host/ui_synthone_tape_test.c $ORIGINAL_FLAGS $ORIGINAL_SOURCES -lm -o "$OUT/test" > "$OUT/compile.log" 2>&1
"$OUT/test" warm > "$OUT/warm-frames.txt" 2> "$OUT/warm.log"
"$OUT/test" force > "$OUT/forced-frames.txt" 2> "$OUT/forced.log"
diff -u "$OUT/forced-frames.txt" "$OUT/warm-frames.txt" > "$OUT/warm-forced.diff"
"$OUT/test" stale > "$OUT/stale-frames.txt" 2> "$OUT/stale.log"
cat "$OUT/warm.log" "$OUT/forced.log" "$OUT/stale.log"
python3 - "$OUT" <<'PY'
from pathlib import Path
import hashlib, json, re, sys
out=Path(sys.argv[1]); warm=(out/'warm-frames.txt').read_text().splitlines(); forced=(out/'forced-frames.txt').read_text().splitlines(); stale=(out/'stale-frames.txt').read_text().splitlines()
assert len(warm)==len(forced)==len(stale)==1536
assert warm==forced
mismatches=[i for i,(a,b) in enumerate(zip(warm,stale)) if a!=b]
assert mismatches, 'Deliberately stale command hashes must fail the framebuffer oracle'
rows={mode:int(re.search(r'(\d+) raster rows', (out/(mode+'.log')).read_text()).group(1)) for mode in ('warm','forced','stale')}
assert rows['warm'] < rows['forced'], rows
counts=re.search(r'^PASS (\d+) direct Synth One tape panels; (\d+) frames; (\d+) live edits; (\d+) checks; \d+ raster rows; \d+ LCD pixels; (\d+) tape rejects$', (out/'warm.log').read_text(), re.M)
assert counts, 'Missing successful tape runtime summary'
panels,frames,edits,checks,rejects=map(int,counts.groups())
parts,themes,banks=(len({frame.split()[field] for frame in warm}) for field in range(3))
assert frames==len(warm) and panels==parts*themes*banks and rejects==0
report={'panels':panels,'banks':banks,'parts':parts,'themes':themes,'frames':frames,'live_edits':edits,'checks':checks,'cached_matches_forced':True,'tape_rejects':rejects,'raster_rows':rows,'negative_control_mismatches':len(mismatches),'first_negative_mismatch':{'line':mismatches[0]+1,'expected':warm[mismatches[0]],'stale':stale[mismatches[0]]},'frame_sha256':hashlib.sha256((out/'warm-frames.txt').read_bytes()).hexdigest()}
(out/'result.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
print(f'PASS {frames} direct Synth One cached framebuffers match forced repaint; stale-command negative control detected')
PY
