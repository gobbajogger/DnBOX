#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
"${CC:-cc}" -std=gnu11 -O2 -fno-fast-math -ffp-contract=off -DX0X_S1C=1 -DX0X_HOST=1 \
    -ffunction-sections -fdata-sections -I"$root/firmware/src" \
    "$root/tests/host/s1c_oscillator_exact.c" "$root/firmware/src/dsp/s1c/s1u.c" \
    -Wl,--gc-sections -lm -o "$out/test"
"$out/test"
