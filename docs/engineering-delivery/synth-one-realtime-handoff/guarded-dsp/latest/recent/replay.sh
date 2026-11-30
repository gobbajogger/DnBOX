#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
model=$1
name=recent-composed-$model
export DN_SOURCE=$here/tree DN_USE_SEPARATE_OUT=1 DN_BENCH_FULL_TAIL=1 DN_BASE_FLAGS_FILE=$here/flags.txt
export DN_COLD_MORE=1 DN_UNIT_FLAGS='{"chicago_drive":"-Oz","breaks":"-Oz","original_chicago_backend":"-Oz","drum808":"-Oz -fno-jump-tables","drum909":"-Os -fno-jump-tables","s1c":"-Os -fno-lto -mllvm -pi32v2-sched-type=3","s1u":"-fno-jump-tables","master":"-fno-jump-tables"}'
code=/workspace/scratch/dnbox-codegen-evidence
bash "$code/build.sh" "$name" "$model"
python3 "$code/audit-prepared.py" "$code/$name/x0x.elf" > "$code/$name/guard-audit.log"
python3 /workspace/scratch/dnbox-20261129-accelerator/audit-island.py "$code/$name/x0x.elf" big >> "$code/$name/guard-audit.log"
bash "$code/replay.sh" "$name" "$model" six,live
python3 /workspace/scratch/dnbox-full-real-time-continuation/verify.py "$model" "$code/$name" "$model-" "$code/$name/x0x.elf" six live
