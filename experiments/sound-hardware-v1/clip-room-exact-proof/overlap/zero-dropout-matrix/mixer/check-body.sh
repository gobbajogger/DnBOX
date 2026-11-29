#!/bin/bash
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd); cd "${1:?control source root}"
out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
for o in 0 2; do
  cc -O$o -ffp-contract=off -Ifirmware/src/dsp "$d/check-body.c" firmware/src/dsp/{drum808,x0x_param}.c -lm -o "$out/check-body-$o"
  "$out/check-body-$o"
done
