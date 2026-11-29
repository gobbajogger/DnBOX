#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export DN_SOURCE="$PWD/dma-tree" DN_USE_SEPARATE_OUT=1 DN_BENCH_FULL_TAIL=1
export DN_BASE_FLAGS_FILE=/workspace/scratch/dnbox-realtime-dsp-redesign/next-toms-flags.txt
export DN_UNIT_FLAGS='{"chicago_drive":"-Oz","drum808":"-fno-unroll-loops","drum909":"-Os"}'
name=canvas-shared-spi-$1
code=/workspace/scratch/dnbox-codegen-evidence
bash "$code/build.sh" "$name" "$1"
python3 "$code/audit-prepared.py" "$code/$name/x0x.elf"
bash "$code/replay.sh" "$name" "$1" six,live
