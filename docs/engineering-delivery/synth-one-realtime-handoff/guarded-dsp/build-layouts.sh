#!/bin/sh
# Emit both native structure layouts used to read back the live instrument.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
fixture=$here/../fixture
source_root=$(realpath "${1:?supply the patched source checkout}")
flags=$(realpath "${2:-$here/flags.txt}")
out=$(realpath -m "${3:-$fixture}")
mkdir -p "$out"
cd "$source_root"
tc=${JIELI_TOOLCHAIN:?set the native toolchain path}
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
for name in target-layout live-arp-layout; do
    # The files contain only whitespace-separated native preprocessor options.
    # shellcheck disable=SC2046
    "$tc/pi32v2/bin/clang" -target pi32v2 -mcpu=r3 -mfprev1 \
        -Iexperiments/original_synth -Ifirmware/src -idirafter "$tc/pi32v2/include" \
        -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 $(cat "$flags") \
        -c "$fixture/$name.c" -o "$tmp/layout.o"
    "$tc/common/bin/objcopy" -O binary -j .rodata "$tmp/layout.o" "$out/$name.bin"
done
