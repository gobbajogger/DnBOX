#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
out=$(mktemp -d "${TMPDIR:-/tmp}/s1c-delay-live.XXXXXX")
trap 'rm -rf "$out"' EXIT HUP INT TERM
${CC:-cc} -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections \
    -DX0X_S1C=1 -Ifirmware/src -include firmware/src/dsp/s1c/s1c_config.h \
    tests/host/s1c_delay_live_test.c firmware/src/app/s1c_part.c \
    firmware/src/dsp/s1pack/s1pack.c firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c \
    -Wl,--gc-sections -lm -o "$out/test"
"$out/test"
