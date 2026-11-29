#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
out=${1:-build/host/s1c-phaser-zero}
mkdir -p "$out"
${CC:-cc} -std=c11 -O2 -ffp-contract=off -DX0X_HOST \
    -Ifirmware/src/dsp/s1c -Ifirmware/src/dsp tests/host/s1c_phaser_zero_test.c -lm -o "$out/test"
"$out/test"
