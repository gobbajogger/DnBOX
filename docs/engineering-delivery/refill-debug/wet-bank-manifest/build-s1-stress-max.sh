#!/bin/bash
set -eo pipefail
D="$(cd "$(dirname "$0")"&&pwd)"
cd "$D/src-host"
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
. tests/host/original_build.sh
flags="-std=c11 -O1 -DX0X_HOST -DX0X_SYNTHONE_PATCH=1 -DX0X_S1C=1 -DDNBOX_DIAG_S1_906_SPLIT=1 -DDNBOX_S1_906_BREAK1_SIZE=0x10000u -DDNBOX_S1_906_BREAK2_SIZE=0xD000u -DDNBOX_DIAG_S1_906_BREAK1_SIZE=0x10000u -DDNBOX_DIAG_S1_906_BREAK2_SIZE=0xD000u -D_POSIX_C_SOURCE=200809L -I. -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen"
cc $flags $ORIGINAL_FLAGS "$D/s1-stress-max-project.c" $ORIGINAL_SOURCES -lm -o "$D/max-stress-test/make-max-stress"
