#!/usr/bin/env bash
set -euo pipefail
source_root=$(realpath "${1:?usage: build-project.sh SOURCE_ROOT OUTPUT_DIRECTORY}")
out=$(realpath -m "${2:?supply an output directory outside the repository}")
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
mkdir -p "$out"
cd "$source_root"
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1 PYTHONDONTWRITEBYTECODE=1
sh host/build_host.sh --generate-only
. tests/host/original_build.sh
cc -std=c11 -O1 -DX0X_HOST -DX0X_SYNTHONE_PATCH=1 -DX0X_S1C=1 -DDNBOX_DIAG_S1_906_SPLIT=1 \
    -DDNBOX_S1_906_BREAK1_SIZE=0x10000u -DDNBOX_S1_906_BREAK2_SIZE=0xD000u \
    -D_POSIX_C_SOURCE=200809L -I. -Ifirmware/src -Ifirmware/src/app \
    -Ifirmware/src/dsp -Ibuild/gen $ORIGINAL_FLAGS "$here/project.c" \
    $ORIGINAL_SOURCES -lm -o "$out/project-builder"
