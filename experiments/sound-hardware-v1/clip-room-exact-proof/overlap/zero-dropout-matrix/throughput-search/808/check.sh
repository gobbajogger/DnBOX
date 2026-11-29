#!/usr/bin/env bash
set -euo pipefail
# Run from the diagnostic full-sine source after copying the unchanged drum808.c.
here=$(cd "$(dirname "$0")" && pwd)
src=$(realpath "${1:?diagnostic source}")
patch_file=$(realpath "${2:?variant patch}")
gen=$(realpath "${3:-$src/build/smk37/gen}")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$src"
cp firmware/src/dsp/drum808.c "$work/base.c"
cp "$work/base.c" "$work/test.c"
patch -s "$work/test.c" < "$patch_file"
for opt in -O0 -O2; do
    f=(-std=c11 -DX0X_HOST "$opt" -ffp-contract=off -fno-fast-math -Ifirmware/src -Ifirmware/src/dsp -I"$gen")
    cc "${f[@]}" -c "$work/base.c" -o "$work/base.o"
    cc "${f[@]}" -c "$work/test.c" -o "$work/test.o"
    nm -g --defined-only "$work/test.o" | awk 'NF==3{print $3,"trial_"$3}' > "$work/names"
    objcopy --redefine-syms "$work/names" "$work/test.o"
    cc "${f[@]}" "$here/check.c" "$work/base.o" "$work/test.o" firmware/src/dsp/x0x_param.c -lm -o "$work/check"
    "$work/check"
done
