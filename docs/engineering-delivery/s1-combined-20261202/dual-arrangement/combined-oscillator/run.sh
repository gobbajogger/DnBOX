#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
base=$(realpath "$1"); cand=$(realpath "$2"); pack=$(realpath "$3"); out=$(realpath -m "$4")
mkdir "$out"
run() (
 cd "$1"; shift; name=$1; shift
 cc -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections \
   -DX0X_HOST=1 -DX0X_S1C=1 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_SILENT_ADVANCE=1 \
   -DDNBOX_DIAG_STEADY_VOICE=1 -DDNBOX_DIAG_LOWCUT_KERNEL=1 -DDNBOX_DIAG_PREPARED_MAC=1 \
   -DDNBOX_DIAG_PREPARED_LEAVES=1 -DDNBOX_DIAG_FMAC=1 -DDNBOX_DIAG_S1_INLINE_DISPATCH=1 \
   -DDNBOX_DIAG_S1_STEADY_EDGE=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_PREFILL_LOWER=1 -DDNBOX_S1_COMMIT_TILE=1 \
   "$@" -Ifirmware/src -include firmware/src/dsp/s1c/s1c_config.h "$d/check.c" \
   firmware/src/app/s1c_part.c firmware/src/dsp/s1pack/s1pack.c firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c \
   -Wl,--gc-sections -lm -o "$out/$name"
 "$out/$name" "$pack" /dev/stdout | sha256sum >"$out/$name.sha"
)
if [[ ${RED:-0} == 1 ]]; then run "$base" red -DTEST_EDGEFREE=1; exit; fi
for edits in 0 1; do
 run "$base" "base-$edits" -DDNBOX_TEST_S1_DIRECTED_LIVE_EDITS="$edits"
 run "$cand" "candidate-$edits" -DDNBOX_TEST_S1_DIRECTED_LIVE_EDITS="$edits" -DTEST_EDGEFREE=1 -DDNBOX_DIAG_S1_EDGEFREE=1 -DDNBOX_DIAG_S1_BLEP_KIND0=1
 cmp "$out/base-$edits.sha" "$out/candidate-$edits.sha"
 cat "$out/candidate-$edits.sha"
done
