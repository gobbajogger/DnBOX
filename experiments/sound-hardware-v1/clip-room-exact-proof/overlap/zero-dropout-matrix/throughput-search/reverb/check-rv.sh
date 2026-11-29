#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
ref=$(realpath "${1:?unpatched control source root}")
cd "${2:?candidate source root}"
a=$(mktemp -d); trap 'rm -rf "$a"' EXIT
for o in 0 2; do
  flags=(-O$o -ffp-contract=off -DX0X_HOST=1 -Ifirmware/src -Ifirmware/src/dsp -Ibuild/gen)
  cc "${flags[@]}" -c "$ref/firmware/src/dsp/fxbus.c" -o "$a/ref.o"
  nm -g --defined-only "$a/ref.o" | awk 'NF==3{print $3,"control_"$3}' >"$a/rebase"
  objcopy --redefine-syms "$a/rebase" "$a/ref.o"
  cc "${flags[@]}" -DDNBOX_PARALLEL_RV_TAIL=1 "$d/check-rv.c" "$a/ref.o" firmware/src/dsp/{x0x_param,drum909}.c -lm -o "$a/check"
  "$a/check"
done
