#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
base=$(realpath "${1:?base attack+square source tree}")
candidate=$(realpath "${2:?packed-byte candidate tree}")
flags_file=$(realpath "${3:?path to native flags}")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
readarray -t flags < <(tr '[:space:]' '\n' <"$flags_file" | grep .)
inc=(-DX0X_HOST -I"$base/firmware/src/dsp" -I"$base/firmware/src" -I"$base/build/nightly-direct-pro/smk37/gen" -ffp-contract=off "${flags[@]}")
for o in 0 2; do
 cc "-O$o" "${inc[@]}" -c "$base/firmware/src/dsp/drum909.c" -o "$work/base.o"
 readarray -t rename < <(nm -g --defined-only "$work/base.o" | awk '{print "-D" $3 "=ref_" $3}')
 cc "-O$o" "${inc[@]}" "${rename[@]}" -c "$base/firmware/src/dsp/drum909.c" -o "$work/ref.o"
 cc "-O$o" "${inc[@]}" -c "$candidate/firmware/src/dsp/drum909.c" -o "$work/try.o"
 cc "-O$o" "${inc[@]}" "$here/test.c" "$work/ref.o" "$work/try.o" "$base/firmware/src/dsp/x0x_param.c" -lm -o "$work/test"
 "$work/test"
done
