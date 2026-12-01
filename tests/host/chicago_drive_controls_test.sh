#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
out=${1:-build/host/chicago-drive-controls}
mkdir -p "$out"
${CC:-cc} -std=c11 -O2 -ffunction-sections -fdata-sections ${SAN_FLAGS:-} \
    tests/host/chicago_drive_controls_test.c experiments/original_synth/chicago_drive.c \
    -Wl,--gc-sections -lm -o "$out/test"
"$out/test"
