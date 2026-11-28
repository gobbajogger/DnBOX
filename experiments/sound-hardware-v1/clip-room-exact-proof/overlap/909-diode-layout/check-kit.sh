#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); b=$(mktemp -d); trap 'rm -rf "$b"' EXIT
cd "${1:?source}"
g=${2:-build/smk37/gen}
for opt in -O0 -O2; do
 f=(-std=c11 -DX0X_HOST "$opt" -ffp-contract=off -fno-fast-math -Ifirmware/src -Ifirmware/src/dsp -I"$g")
 cc "${f[@]}" -c "${BASE_909:?path to the prepared baseline drum909.c}" -o "$b/base.o"
 for v in 1 2;do
  cc "${f[@]}" -DDNBOX_D9_DIODE_TABLE=$v -c firmware/src/dsp/drum909.c -o "$b/test.o"
  nm -g --defined-only "$b/test.o" | awk 'NF==3{print $3,"trial_"$3}' > "$b/names"
  objcopy --redefine-syms "$b/names" "$b/test.o"
  cc "${f[@]}" "$d/check-kit.c" "$b/base.o" "$b/test.o" firmware/src/dsp/x0x_param.c -lm -o "$b/check"
  "$b/check"
 done
done
