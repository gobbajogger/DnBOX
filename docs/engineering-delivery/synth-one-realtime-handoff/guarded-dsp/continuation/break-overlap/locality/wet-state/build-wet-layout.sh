#!/bin/sh
# Probe layout using the same vendor ABI and defines as the firmware.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
src=$(realpath "${1:?source root}")
flags=$(realpath "${2:?diagnostic flags file}")
out=$(realpath -m "${3:?output layout binary}")
tc=$(realpath "${JIELI_TOOLCHAIN:?vendor toolchain root}")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$src"
# shellcheck disable=SC2046
"$tc/pi32v2/bin/clang" -target pi32v2 -mcpu=r3 -mfprev1 \
    -Iexperiments/original_synth -Ifirmware/src -idirafter "$tc/pi32v2/include" \
    -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 $(cat "$flags") \
    -c "$here/wet-layout.c" -o "$tmp/layout.o"
"$tc/common/bin/objcopy" -O binary -j .rodata "$tmp/layout.o" "$out"
