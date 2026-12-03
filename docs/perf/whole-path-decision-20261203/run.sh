#!/bin/bash
set -euo pipefail
ulimit -c 0
d="$(cd "$(dirname "$0")" && pwd)"
b="${1:-/tmp/dnperf/packed-room-frame-noise}"
pack="${2:-/tmp/dnperf/s1-906.pack}"
out="$(mktemp -d "$d/.proof.XXXXXX")"
trap 'rm -rf "$out"' EXIT
cat >"$out/flags" <<'FLAGS'
-DDNBOX_S1_SILENT_ADVANCE=1
-DDNBOX_DIAG_STEADY_VOICE=1
-DDNBOX_DIAG_LOWCUT_KERNEL=1
-DDNBOX_DIAG_PREPARED_MAC=1
-DDNBOX_DIAG_PREPARED_LEAVES=1
-DDNBOX_DIAG_FMAC=1
-DDNBOX_DIAG_S1_INLINE_DISPATCH=1
-DDNBOX_DIAG_S1_INLINE_OSC_PAIR=1
-DDNBOX_DIAG_S1_STEADY_EDGE=1
-DDNBOX_S1_PREFILL_LOWER=1
-DDNBOX_S1_COMMIT_TILE=1
-DDNBOX_DIAG_S1_ROOM_SPAN=1
-DDNBOX_DIAG_S1_KIND0_TAG=1
-DDNBOX_DIAG_S1_SAMPLE_GROUP=1
-DDNBOX_DIAG_S1_ROOM_DIRECT_STATE=1
-DDNBOX_ROOM_LFO_TILE=8u
-DDNBOX_DIAG_S1_XL_CALL_ONCE=1
-DDNBOX_DIAG_S1_ROOM_LFO_TILE=1
-DDNBOX_DIAG_S1_FIXED_WET_COEFFS=1
-DDNBOX_DIAG_S1_ROOM_INLINE_HP=1
-DDNBOX_DIAG_S1_EDGEFREE=1
-DDNBOX_DIAG_S1_BLEP_KIND0=1
-DDNBOX_DIAG_S1_INTEDGE=1
-DDNBOX_DIAG_S1_DROP_FP_EDGEFREE=1
-DDNBOX_DIAG_S1_PHASER_UNROLL4=1
-DDNBOX_DIAG_S1_PHASER_GUARD_TILE=1
-DDNBOX_DIAG_S1_ATTACK_DRIVE=1
-DDNBOX_DIAG_S1_ATTACK_LOCAL_BOUND=1
-DDNBOX_DIAG_S1_SQUARE_SUB_SIGN=1
-DDNBOX_DIAG_S1_DIRECT_KIND0=1
-DDNBOX_DIAG_S1_GENERIC_ENV_COLD=1
-DDNBOX_DIAG_S1_KIND0_Q32_RANGE=1
-DDNBOX_DIAG_S1_FRAME_NOISE_LFO=1
FLAGS
run() {
  local kind="$1" directed="$2" overlay=() flag=()
  if [[ "$kind" != base ]]; then
    flag=(-DTEST_FRAME_ACTIVATION=1 -DDNBOX_DIAG_S1_FRAME_ACTIVATION=1)
    if [[ "$kind" == candidate ]]; then overlay=(-I"$d/overlay"); fi
  fi
  if [[ "${MEASURE_CODEGEN:-0}" == 1 && "$kind" == candidate ]]; then
    flag=(-DDNBOX_DIAG_S1_FRAME_ACTIVATION=1)
  fi
  (
    cd "$b"
    "${CC:-cc}" -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections \
      -DX0X_HOST=1 -DX0X_S1C=1 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_WORK_SPLIT=1 \
      -DDNBOX_TEST_S1_ROOM_TILE_LOAD=1 -DDNBOX_TEST_S1_DIRECTED_LIVE_EDITS="$directed" \
      @"$out/flags" "${flag[@]}" "${overlay[@]}" -Ifirmware/src -Ifirmware/src/dsp/s1c \
      -include firmware/src/dsp/s1c/s1c_config.h "$d/check.c" \
      firmware/src/app/s1c_part.c firmware/src/dsp/s1pack/s1pack.c \
      firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c \
      -Wl,--gc-sections -lm -o "$out/$kind"
  )
  if [[ "${MEASURE_CODEGEN:-0}" == 1 ]]; then
    local sym
    sym="$(nm "$out/$kind" | awk '$3 ~ /^voice_run_generic/ {print $3;exit}')"
    printf '%s %s\n' "$kind" "$sym" >&2
    nm -S "$out/$kind" | grep -F " $sym"
    objdump -d --disassemble="$sym" "$out/$kind" >"$d/$kind.host-dis"
  fi
  "$out/$kind" "$pack" /dev/stdout | sha256sum >"$out/$kind.sha"
  cat "$out/$kind.sha"
}
if [[ "${RED:-0}" == 1 ]]; then run red 1; exit; fi
read -r -a suites <<<"${SUITES:-0 1}"
for directed in "${suites[@]}"; do
  run base "$directed"
  run candidate "$directed"
  cmp "$out/base.sha" "$out/candidate.sha"
done
