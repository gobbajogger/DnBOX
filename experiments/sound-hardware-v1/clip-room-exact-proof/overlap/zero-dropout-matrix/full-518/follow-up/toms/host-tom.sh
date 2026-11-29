#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); cd "$d/fw"
b=$(mktemp -d); trap 'rm -rf "$b"' EXIT
sed 's/d9_tom_body_span(t, p, bus->y, m);/d9_tom_trial_ticks += (unsigned)m; d9_tom_body_span(t, p, bus->y, m);/' firmware/src/dsp/drum909.c | sed '/^#define D9_VCA_VT/i uint32_t d9_tom_trial_ticks;' >"$b/trial.c"
for O in -O0 -O2; do
 f=(-std=c11 -DX0X_HOST "$O" -ffp-contract=off -fno-fast-math -Ifirmware/src -Ifirmware/src/dsp -Ibuild/smk37/gen)
 cc "${f[@]}" -c "$d/../base909.c" -o "$b/base.o"
 cc "${f[@]}" -c "$b/trial.c" -o "$b/test.o"
 nm -g --defined-only "$b/test.o" | awk 'NF==3{print $3,"trial_"$3}' > "$b/names"
 objcopy --redefine-syms "$b/names" "$b/test.o"
 cc "${f[@]}" "$d/check-tom.c" "$b/base.o" "$b/test.o" firmware/src/dsp/x0x_param.c -lm -o "$b/check"
 "$b/check"
done
