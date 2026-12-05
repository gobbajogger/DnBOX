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
   -DDNBOX_DIAG_PREPARED_LEAVES=1 -DDNBOX_DIAG_FMAC=1 -DDNBOX_DIAG_S1_INLINE_DISPATCH=1 -DDNBOX_DIAG_S1_INLINE_OSC_PAIR=1 \
   -DDNBOX_DIAG_S1_STEADY_EDGE=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_PREFILL_LOWER=1 -DDNBOX_S1_COMMIT_TILE=1 \
   -DDNBOX_DIAG_S1_OUTLINE_KR=1 -DDNBOX_DIAG_S1_LATE_FOLD=1 -DDNBOX_DIAG_S1_KR16=1 -DDNBOX_S1_LAZY_PEER=1 -DDNBOX_DIAG_S1_NOKR_DRY_TILE=1 -DDNBOX_DIAG_S1_ROOM_SPAN=1 -DDNBOX_DIAG_S1_FIXED_WET_COEFFS=1 -DDNBOX_DIAG_S1_ROOM_INLINE_HP=1 -DDNBOX_DIAG_S1_EDGEFREE=1 -DDNBOX_DIAG_S1_BLEP_KIND0=1 -DDNBOX_DIAG_S1_INTEDGE=1 -DDNBOX_DIAG_S1_DROP_FP_EDGEFREE=1 -DDNBOX_DIAG_S1_PHASER_UNROLL4=1 -DDNBOX_DIAG_S1_PHASER_GUARD_TILE=1 \
   "$@" -Ifirmware/src -include firmware/src/dsp/s1c/s1c_config.h "$d/check.c" \
   firmware/src/app/s1c_part.c firmware/src/dsp/s1pack/s1pack.c firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c \
   -Wl,--gc-sections -lm -o "$out/$name"
 "$out/$name" "$pack" /dev/stdout | sha256sum >"$out/$name.sha"
)
if [[ ${RED:-0} == 1 ]]; then run "$base" red -DTEST_EDGEFREE=1; exit; fi
for edits in 0 1; do
 run "$base" "base-$edits" -DDNBOX_DIAG_S1_SQUARE_SUB_SIGN=1 -DDNBOX_DIAG_S1_ATTACK_LOCAL_BOUND=1 -DDNBOX_DIAG_S1_ATTACK_DRIVE=1 -DDNBOX_TEST_S1_DIRECTED_LIVE_EDITS="$edits" -DDNBOX_DIAG_S1_DIRECT_KIND0=1 -DDNBOX_DIAG_S1_GENERIC_ENV_COLD=1 -DDNBOX_DIAG_S1_KIND0_Q32_RANGE=1
 run "$cand" "candidate-$edits" -DDNBOX_DIAG_S1_SQUARE_SUB_SIGN=1 -DDNBOX_DIAG_S1_SAMPLE_GROUP=1 -DDNBOX_DIAG_S1_GROUP_NOISE=1 -DDNBOX_DIAG_S1_GROUP_FIELDS=1 -DDNBOX_DIAG_S1_ATTACK_LOCAL_BOUND=1 -DDNBOX_TEST_S1_DIRECTED_LIVE_EDITS="$edits" -DDNBOX_DIAG_S1_DIRECT_KIND0=1 -DDNBOX_DIAG_S1_GENERIC_ENV_COLD=1 -DDNBOX_DIAG_S1_KIND0_Q32_RANGE=1 -DDNBOX_DIAG_S1_ATTACK_DRIVE=1
 cmp "$out/base-$edits.sha" "$out/candidate-$edits.sha"
 cat "$out/candidate-$edits.sha"
done
