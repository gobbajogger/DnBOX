#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
model=$1
profile=stock-delay-upper-data-$model
mode=${MODE:-normal}
if [[ "$mode" != normal ]]; then profile=stock-delay-upper-data-$mode-$model; fi
scratch=/workspace/scratch
export DN_SOURCE="$PWD/tree" DN_USE_SEPARATE_OUT=1 DN_BENCH_FULL_TAIL=1
export DN_BASE_FLAGS_FILE="$scratch/dnbox-realtime-dsp-redesign/next-toms-flags.txt"
if [[ "$mode" == proof ]]; then
    cp "$DN_BASE_FLAGS_FILE" "$PWD/proof-flags.txt"
    echo -DDNBOX_DIAG_PEER_CHICAGO_TEST=1 >> "$PWD/proof-flags.txt"
    export DN_BASE_FLAGS_FILE="$PWD/proof-flags.txt"
elif [[ "$mode" == fail ]]; then
    cp "$DN_BASE_FLAGS_FILE" "$PWD/fail-flags.txt"
    echo -DDNBOX_DIAG_PEER_CHICAGO_FAIL=1 >>"$PWD/fail-flags.txt"
    export DN_BASE_FLAGS_FILE="$PWD/fail-flags.txt"
fi
export DN_UNIT_FLAGS='{"chicago_drive":"-Oz","drum808":"-fno-unroll-loops -fno-jump-tables","s1c":"-Os -fno-lto -mllvm -pi32v2-sched-type=3","master":"-fno-jump-tables","s1u":"-fno-jump-tables","drum909":"-Os -fno-jump-tables","original_chicago_backend":"-Oz","breaks":"-Oz"}'
bash "$scratch/dnbox-codegen-evidence/build.sh" "$profile" "$model"
out=$scratch/dnbox-codegen-evidence/$profile
python3 "$scratch/dnbox-codegen-evidence/audit-prepared.py" "$out/x0x.elf" > "$out/check-branches.txt"
python3 "$scratch/dnbox-20261129-accelerator/audit-island.py" "$out/x0x.elf" big >>"$out/check-branches.txt"
if [[ "$mode" == proof ]]; then exit 0; fi
bash "$scratch/dnbox-codegen-evidence/replay.sh" "$profile" "$model" "${2:-six,live}"
