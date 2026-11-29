#!/usr/bin/env bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); cd "$d/src"
b=$(mktemp -d); trap 'rm -rf "$b"' EXIT
for O in -O0 -O2; do
  f=(-std=c11 -DX0X_HOST "$O" -ffp-contract=off -fno-fast-math -Ifirmware/src -Ifirmware/src/dsp -Ibuild/smk37/gen)
  cc "${f[@]}" -c ../base909.c -o "$b/base.o"
  cc "${f[@]}" -DD9_NEAR_SAMPLE_PROBE=1 -c firmware/src/dsp/drum909.c -o "$b/test.o"
  nm -g --defined-only "$b/test.o" | awk 'NF==3{print $3,"trial_"$3}' > "$b/names"
  objcopy --redefine-syms "$b/names" "$b/test.o"
  cc "${f[@]}" ../check-reader.c "$b/base.o" "$b/test.o" firmware/src/dsp/x0x_param.c -lm -o "$b/check"
  "$b/check"
done
