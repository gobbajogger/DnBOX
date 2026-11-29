#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
model=${1:?model} lanes=${2:?lower_voice_count}
scratch=/workspace/scratch
export DN_SOURCE="$PWD/tom" DN_USE_SEPARATE_OUT=1 DN_BENCH_FULL_TAIL=1
export DN_BASE_FLAGS_FILE="$scratch/dnbox-20261129-reuse/delay/flags.txt"
export DN_UNIT_FLAGS='{"chicago_drive":"-Oz","drum808":"-fno-unroll-loops -fno-jump-tables","drum909":"-Os -fno-jump-tables","s1c":"-Os -fno-lto -fno-jump-tables -mllvm -pi32v2-sched-type=3","s1u":"-fno-jump-tables","master":"-fno-jump-tables"}'
export DN_TU_UNITS=''
if [ "$lanes" != 2 ]; then
  # Global split layout is baked into the runtime workspace type, including unity units.
  # The added switch selects the count in the common header after the baseline flags apply.
  export DN_BASE_FLAGS_FILE="$PWD/tom-flags-${lanes}.txt"
  cp "$scratch/dnbox-20261129-reuse/delay/flags.txt" "$DN_BASE_FLAGS_FILE"
  echo "-DDNBOX_DIAG_SPLIT_LOWER=${lanes} -DDNBOX_DIAG_LIVE_TOM_PREFIX=1" >>"$DN_BASE_FLAGS_FILE"
fi
profile="wide-live-tom-${lanes}-${model}"
bash "$scratch/dnbox-codegen-evidence/build.sh" "$profile" "$model"
python3 "$scratch/dnbox-codegen-evidence/audit-prepared.py" "$scratch/dnbox-codegen-evidence/$profile/x0x.elf" >"${profile}-guard.log"
python3 "$scratch/dnbox-20261129-accelerator/audit-island.py" "$scratch/dnbox-codegen-evidence/$profile/x0x.elf" wide >>"${profile}-guard.log"
bash "$scratch/dnbox-codegen-evidence/replay.sh" "$profile" "$model" six,live
python3 "$scratch/dnbox-full-real-time-continuation/verify.py" "$model" "$scratch/dnbox-codegen-evidence/$profile" "$model-" "$scratch/dnbox-codegen-evidence/$profile/x0x.elf" six live
