#!/bin/bash
set -euo pipefail
src=$(realpath "${1:?source checkout}")
bin=$(realpath "${2:?candidate package}")
elf=$(realpath "${3:?matching elf}")
ref="$4"; bundle="$5"; out="$6"
emu=/workspace/scratch/3a7051e761a0/restored-gate/fm1-live-ba83317a
bash "$bundle/stage-replay.sh" "$src" "$bin" "$ref/pro.ctl" "$ref/pro.seed" "$bundle/codex-project.objects" "$emu" "$out"
python3 "$bundle/full-receipt.py" "$elf" "$bundle/layout.s" "$out" > "$out/receipt.json"
