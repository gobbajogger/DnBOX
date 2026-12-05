#!/bin/bash
set -euo pipefail
testdir=$(cd "$(dirname "$0")" && pwd)
base=$(realpath "$1")/firmware/src/dsp
test=$(realpath "$2")/firmware/src/dsp
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
mapfile -t names < <(grep -E '^(void|int|float|const).*drum808_[a-z0-9_]+\(' "$base/drum808.h" | sed -E 's/.*(drum808_[a-z0-9_]+)\(.*/\1/')
rename=(-Drender_bank=baseline_bank -Ddrum808_quiet=baseline_quiet)
for n in "${names[@]}"; do rename+=("-D$n=baseline_${n#drum808_}"); done
for o in 0 2; do
  opts=(-std=c99 -O"$o" -ffp-contract=off -Wall -Wextra -Werror)
  cc "${opts[@]}" -I"$base" "${rename[@]}" -c "$testdir/unit.c" -o "$out/base.o"
  cc "${opts[@]}" -I"$test" -DTEST_CANDIDATE -c "$testdir/unit.c" -o "$out/test.o"
  cc "${opts[@]}" -I"$test" "$testdir/check.c" "$test/x0x_param.c" "$out/base.o" "$out/test.o" -lm -o "$out/check"
  "$out/check"
done
