#!/bin/sh
# Build the project serializer and the target-native RAM readback layout.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
source_root=$(realpath "${1:?usage: build-project-builder.sh SOURCE [TARGET_LAYOUT_BIN]}")
layout=${2:-$here/target-layout.bin}
tc=${JIELI_TOOLCHAIN:?set JIELI_TOOLCHAIN to the pinned JieLi toolchain}
cd "$source_root"
sh host/build_host.sh --generate-only
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
. tests/host/original_build.sh
cc -std=c11 -O1 -DX0X_HOST -DX0X_SYNTHONE_PATCH=1 -DX0X_S1C=1 -DDNBOX_DIAG_S1_906_SPLIT=1 \
    -D_POSIX_C_SOURCE=200809L -I. -Ifirmware/src -Ifirmware/src/app \
    -Ifirmware/src/dsp -Ibuild/gen $ORIGINAL_FLAGS "$here/project.c" \
    $ORIGINAL_SOURCES -lm -o "$here/project-builder-new"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
"$tc/pi32v2/bin/clang" -target pi32v2 -mcpu=r3 -mfprev1 \
    -Iexperiments/original_synth -Ifirmware/src -idirafter "$tc/pi32v2/include" \
    -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -c "$here/target-layout.c" -o "$tmp/layout.o"
"$tc/common/bin/objcopy" -O binary -j .rodata "$tmp/layout.o" "$layout"
mv "$here/project-builder-new" "$here/project-builder"
