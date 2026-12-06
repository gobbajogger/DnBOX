#!/usr/bin/env bash
set -euo pipefail
base=$(realpath "${1:?baseline firmware root}")
cand=$(realpath "${2:?candidate firmware root}")
pack=$(realpath "${3:?pinned factory pack}")
flags=$(realpath "${4:?shared host flags}")
out=$(realpath -m "${5:?fresh output directory}")
probe="$base/docs/engineering-delivery/s1-combined-20261202/dual-arrangement/sample-group-probe/check.c"
mkdir "$out"
mapfile -t defs < <(tr '[:space:]' '\n' <"$flags" | grep '^-D')
run() (
  cd "$1"; local mode="$2" tag="$3"
  "${CC:-cc}" -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections \
    -DX0X_HOST=1 -DX0X_S1C=1 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_LAZY_PEER=1 \
    -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_SPLIT_START=2 -DS1C_SPLIT_SPAN=256u \
    -DDNBOX_TEST_S1_DIRECTED_LIVE_EDITS="$mode" \
    "${defs[@]}" -Ifirmware/src "$probe" firmware/src/app/s1c_part.c \
    firmware/src/dsp/s1pack/s1pack.c firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c \
    -Wl,--gc-sections -lm -o "$out/$tag"
  "$out/$tag" "$pack" /dev/stdout 2>"$out/$tag.log" | sha256sum > "$out/$tag.sha"
)
for mode in 0 1; do
  run "$base" "$mode" "control-$mode"
  run "$cand" "$mode" "candidate-$mode"
  cmp "$out/control-$mode.sha" "$out/candidate-$mode.sha"
  cat "$out/candidate-$mode.sha"
done
