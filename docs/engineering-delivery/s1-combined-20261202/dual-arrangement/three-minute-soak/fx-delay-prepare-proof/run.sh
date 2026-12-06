#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
set -euo pipefail
cd "$(dirname "$0")"
src="${DNBOX_DSP_SRC:?set DNBOX_DSP_SRC to firmware/src/dsp}"
gen="${DNBOX_GEN_INCLUDE:?set DNBOX_GEN_INCLUDE to the generated header directory}"
cc=${CC:-cc}
common=(-std=c99 -O2 -Wall -Wextra -Werror -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections -DX0X_HOST=1 -I"$src" -I"$gen")
if [[ ${1:-} == red ]]; then
    "$cc" "${common[@]}" -Wno-unused-function -DNEGATIVE proof.c "$src/fxbus.c" "$src/drum909.c" "$src/x0x_param.c" -Wl,--gc-sections -lm -o proof-red
    set +e
    ./proof-red > red.log 2>&1
    rc=$?
    set -e
    test "$rc" = 1
    grep -Fx 'PCM word mismatch at span 0 (7 frames, type 0, ping 0, pos 7)' red.log
else
    for linear in 0 1; do
        "$cc" "${common[@]}" -DDNBOX_DIAG_LINEAR_VERB="$linear" proof.c "$src/fxbus.c" fxbus-candidate.c "$src/drum909.c" "$src/x0x_param.c" -Wl,--gc-sections -lm -o "proof-$linear"
        "./proof-$linear"
    done
fi
