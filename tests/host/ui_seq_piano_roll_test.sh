#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Shipping compact engines and the real production 240x240 renderer/input path.
set -eu
cd "$(dirname "$0")/../.."
OUT=${1:-build/host/ui-seq-piano-roll}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
FLAGS="${X0X_HOST_DEFS:-} -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -DX0X_SMK_CAPTIONS=1 -DX0X_BASS_PRESET_PREVIEW=1 -DX0X_BASS_TAGGED_SOUND=1"
run() {
    X0X_HOST_DEFS="$FLAGS ${2:-}" SMC_UI_OUT="$OUT/$1" \
        SMC_UI_TEST_FILE=tests/host/ui_seq_piano_roll_test.c sh tests/host/smc_ui_test.sh
}
run base > "$OUT/base.log" 2>&1 || { cat "$OUT/base.log"; exit 1; }
tail -1 "$OUT/base.log"
TAPE='-DX0X_UI_SMALL_CANVAS=1 -DX0X_CANVAS_TAPE=1 -DX0X_CANVAS_TAPE_FINAL=1 -DDNBOX_UI_TAPE_THIN_RASTER=1 -DDNBOX_UI_TAPE_DMA_OVERLAY=1'
run tape "$TAPE" > "$OUT/tape.log" 2>&1 || { cat "$OUT/tape.log"; exit 1; }
tail -1 "$OUT/tape.log"
"$OUT/tape/test" warm > "$OUT/warm-frames.txt"
"$OUT/tape/test" force > "$OUT/forced-frames.txt"
diff -u "$OUT/forced-frames.txt" "$OUT/warm-frames.txt" > "$OUT/warm-forced.diff"
echo "PASS production tape cached framebuffers match forced repaint"
if [ "${PIANO_ROLL_MUTANTS:-1}" = 0 ]; then exit 0; fi
mutant() {
    name=$1; marker=$2; old=$3; new=$4
    src="$OUT/mut-$name/ui.c"
    mkdir -p "$OUT/mut-$name"
    python3 - "$src" "$old" "$new" <<'PY'
from pathlib import Path
import sys
source = Path('firmware/src/app/ui.c').read_text()
path, old, new = sys.argv[1:]
assert source.count(old) == 1, old
Path(path).write_text(source.replace(old, new))
PY
    if run "mut-$name" "-DX0X_HOST_UI_SOURCE=\"$src\"" > "$OUT/mut-$name.log" 2>&1; then
        echo "MUTANT SURVIVED $name"; exit 1
    fi
    grep -q "^FAIL $marker " "$OUT/mut-$name.log" || {
        echo "Mutant failed without its runtime witness: $name"
        tail -20 "$OUT/mut-$name.log"; exit 1
    }
    echo "mutant rejected: $name ($marker)"
}
mutant seq-backdrop SEQ_KEYBOARD_BLACK_KEY_MISSING \
    '    draw_piano_roll(ph < len ? ph - step_of(0) : -1, lo, hi, o);' \
    '    if (gen) draw_piano_roll(ph < len ? ph - step_of(0) : -1, lo, hi, o);'
mutant root-only CHORD_PITCH_MISSING \
    '            int count = roll_notes(bp->step[start].note, start, chord, notes);' \
    '            int count = roll_notes(bp->step[start].note, start, chord, notes) ? 1 : 0;'
mutant wrong-owner CHORD_PITCH_MISSING \
    '        int lane = held_chord_find(proj.arr.lane, seq.ppat[ui.part], b, c);' \
    '        int lane = held_chord_find(proj.arr.lane, seq.ppat[ui.part], b ^ 1, c);'
mutant stopped-playhead STOPPED_PLAYHEAD_RETAINED \
    '    int ph = seq.playing ? eng_step[TRK_BASS0 + b] : -1, lo = 127, hi = 0;' \
    '    int ph = eng_step[TRK_BASS0 + b], lo = 127, hi = 0;'
echo "PASS ui-seq-piano-roll (production framebuffer + 4 runtime negatives)"
