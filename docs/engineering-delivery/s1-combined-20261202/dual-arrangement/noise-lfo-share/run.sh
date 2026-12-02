#!/bin/bash
set -euo pipefail
testdir=$(cd "$(dirname "$0")" && pwd)
base=$(realpath "$1")
cand=$(realpath "$2")
pack=$(realpath "$3")
out=$(realpath -m "$4")
mkdir "$out"
check () (
 cd "$1"; shift
 name="$1"; shift
 "${CC:-cc}" -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections \
  -DX0X_HOST=1 -DX0X_S1C=1 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_SILENT_ADVANCE=1 \
  -DDNBOX_DIAG_STEADY_VOICE=1 -DDNBOX_DIAG_LOWCUT_KERNEL=1 -DDNBOX_DIAG_PREPARED_MAC=1 \
  -DDNBOX_DIAG_PREPARED_LEAVES=1 -DDNBOX_DIAG_FMAC=1 -DDNBOX_DIAG_S1_INLINE_DISPATCH=1 \
  -DDNBOX_DIAG_S1_STEADY_EDGE=1 -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_PREFILL_LOWER=1 -DDNBOX_S1_COMMIT_TILE=1 \
  "$@" -Ifirmware/src -include firmware/src/dsp/s1c/s1c_config.h "$testdir/check.c" \
  firmware/src/app/s1c_part.c firmware/src/dsp/s1pack/s1pack.c firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c \
  -Wl,--gc-sections -lm -o "$out/$name"
 "$out/$name" "$pack" /dev/stdout | sha256sum >"$out/$name.sha"
)
for directed in ${TEST_NOISE_CASES:-0 1 2}; do
 options=(-DTEST_NOISE_DIRECTED="$directed")
 if [[ $directed == 2 ]]; then options+=(-DTEST_NOISE_SPLIT=1 -DDNBOX_S1_COMMIT_TEST=1 -DDNBOX_S1_SPLIT_START=2); fi
 check "$base" "base-$directed" "${options[@]}"
 check "$cand" "candidate-$directed" "${options[@]}" -DDNBOX_DIAG_S1_NOISE_LFO_SHARE=1 -DTEST_NOISE_SHARE=1
 cmp "$out/base-$directed.sha" "$out/candidate-$directed.sha"
 cat "$out/candidate-$directed.sha"
done
