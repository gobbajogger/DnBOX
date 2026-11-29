#!/bin/bash
set -euo pipefail
d=$(realpath "$1"); v="$2"; s="$d/fw"; o="$d/result"
W=/workspace/scratch/3a7051e761a0
f="$d/proof/overlap/zero-dropout-matrix/full-518"
j="$W/prereqs/toolchain/pi32v2"
if [[ ! -f "$o/layout.s" ]]; then
"$j/bin/clang" -target pi32v2 -isystem "$j/include" -I "$s/firmware/src" -I "$s/firmware/src/dsp" -I "$s/experiments/original_synth" -DX0X_ORIGINAL_SYNTH=1 -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -S "$f/layout.c" -o "$o/layout.s"
fi
bash "$f/stage-replay.sh" "$s" "$o/$v-pro.fwsc" "$o/controller.bin" "$o/seed.bin" "$o/project.objects" "$W/restored-gate/fm1-live-ba83317a" "$o/run-$v"
python3 "$f/full-receipt.py" "$o/$v-pro.elf" "$o/layout.s" "$o/run-$v" > "$o/run-$v/receipt.json"
