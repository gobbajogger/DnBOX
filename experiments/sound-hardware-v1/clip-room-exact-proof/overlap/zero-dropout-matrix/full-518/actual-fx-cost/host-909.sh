#!/usr/bin/env bash
set -euo pipefail
S=$(realpath "${1:?composed source with build/gen already present}")
D=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
src=firmware/src/dsp/drum909.c
cp "$S/$src" base.c; mkdir -p "${src%/*}"; cp base.c "$src"
patch -p1 < "$D/909-integer-difference.patch"
flags=(-I"$S/firmware/src/dsp" -I"$S/firmware/src" -I"$S/build/gen" -ffp-contract=off)
for o in 0 2; do
 cc -O"$o" "${flags[@]}" -c base.c -o base.o
 mapfile -t aliases < <(nm -g --defined-only base.o | awk '{print "-D" $3 "=ref_" $3}')
 cc -O"$o" "${flags[@]}" "${aliases[@]}" -c base.c -o ref.o
 cc -O"$o" "${flags[@]}" -c "$src" -o trial.o
 cc -O"$o" "${flags[@]}" "$D/check-909-interpolate.c" trial.o ref.o "$S/firmware/src/dsp/x0x_param.c" -lm -o check
 ./check
done
