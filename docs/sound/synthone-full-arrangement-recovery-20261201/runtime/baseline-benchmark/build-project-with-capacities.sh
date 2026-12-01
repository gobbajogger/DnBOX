#!/bin/sh
set -eu
sh host/build_host.sh --generate-only
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
. tests/host/original_build.sh
cc -std=c11 -O1 -DX0X_HOST -DX0X_SYNTHONE_PATCH=1 -DX0X_S1C=1 -DDNBOX_DIAG_S1_906_SPLIT=1 \
    -D_POSIX_C_SOURCE=200809L -I. -Ifirmware/src -Ifirmware/src/app \
    -Ifirmware/src/dsp -Ibuild/gen "$3" "$4" $ORIGINAL_FLAGS "$1" $ORIGINAL_SOURCES -lm -o "$2"
