#!/bin/bash
set -euo pipefail
O=$(cd "$(dirname "$0")" && pwd)
R=/tmp/dnperf
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 PYTHONDONTWRITEBYTECODE=1 TMPDIR="$O"
python3 -B "$O/derive.py" "$R/p627-wet-fixture-owner/project-wet.c" > "$O/project-wet-unlike.c"
cd "$R/src"
. tests/host/original_build.sh
flags="-std=c11 -O1 -DX0X_HOST -DX0X_SYNTHONE_PATCH=1 -DX0X_S1C=1 -DDNBOX_DIAG_S1_906_SPLIT=1 -DDNBOX_S1_906_BREAK1_SIZE=0x10000u -DDNBOX_S1_906_BREAK2_SIZE=0xD000u -D_POSIX_C_SOURCE=200809L -I. -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -I$R/k0-packed-tag/build/nightly-direct-pro/smk37/gen"
cc $flags $ORIGINAL_FLAGS "$O/project-wet-unlike.c" $ORIGINAL_SOURCES -lm -o "$O/project-wet-unlike"
