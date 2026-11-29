#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
set -euo pipefail
cd "$(dirname "$0")/../.."
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
src=firmware/src/dsp/s1c
flags=(-O2 -std=c11 -DX0X_HOST=1 -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=0
       -DS1_VOICE_WORKER_TEST=1 -ffp-contract=off -fno-fast-math
       -ffunction-sections -fdata-sections -Ifirmware/src "-I$src")
python3 tools/pack_synthone_factory.py "$out/factory.pack"
"${CC:-cc}" "${flags[@]}" -c "$src/s1c.c" -o "$out/serial.o"
# Separate engine globals allow the reference to stay serial during quarantine.
nm -g --defined-only "$out/serial.o" | awk 'NF==3 {print $3,"candidate_"$3}' > "$out/rename"
objcopy --redefine-syms "$out/rename" "$out/serial.o" "$out/worker.o"
"${CC:-cc}" "${flags[@]}" tests/host/s1c_worker_recovery.c \
    "$out/serial.o" "$out/worker.o" firmware/src/app/s1c_part.c \
    "$src/s1u.c" "$src/s1c_front.c" firmware/src/dsp/s1pack/s1pack.c \
    -lm -Wl,--gc-sections -o "$out/check"
for consumed in 8 64; do "$out/check" "$consumed" "$out/factory.pack"; done
