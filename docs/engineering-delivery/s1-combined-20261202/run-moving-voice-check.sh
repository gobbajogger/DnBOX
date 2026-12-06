#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
[ "$#" = 4 ] || { echo "usage: $0 baseline candidate exact-906.pack new-output-dir" >&2; exit 2; }
source=$(realpath "${S1_VOICE_CHECK_SOURCE:-$(dirname "$0")/moving-voice-check.c}")
base=$(realpath "$1")
candidate=$(realpath "$2")
pack=$(realpath "$3")
out=$(realpath -m "$4")
mkdir "$out"
printf 'd5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43  %s\n' "$pack" | sha256sum -c -
build() (
    cd "$1"
    test_define=
    if [ "$2" = candidate ] && [ "${S1_TEST_PLAIN_MORPH:-0}" = 1 ]; then
        test_define=-DDNBOX_TEST_PLAIN_MORPH
    fi
    "${CC:-cc}" $test_define -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections \
        -DX0X_S1C=1 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_SILENT_ADVANCE=1 \
        -DDNBOX_DIAG_STEADY_VOICE=1 -DDNBOX_DIAG_LOWCUT_KERNEL=1 -DDNBOX_DIAG_PREPARED_MAC=1 \
        -DDNBOX_DIAG_PREPARED_LEAVES=1 -DDNBOX_DIAG_FMAC=1 \
        -DDNBOX_S1_WORK_SPLIT=1 -DDNBOX_S1_PREFILL_LOWER=1 -DDNBOX_S1_COMMIT_TILE=1 \
        -Ifirmware/src -include firmware/src/dsp/s1c/s1c_config.h "$source" \
        firmware/src/app/s1c_part.c firmware/src/dsp/s1pack/s1pack.c \
        firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c \
        -Wl,--gc-sections -lm -o "$out/$2"
    "$out/$2" "$pack" "$out/$2.bin"
)
build "$base" baseline
build "$candidate" candidate
cmp "$out/baseline.bin" "$out/candidate.bin"
sha256sum "$out/candidate.bin"
