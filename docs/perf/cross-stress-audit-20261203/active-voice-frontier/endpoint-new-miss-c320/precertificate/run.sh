#!/bin/bash
set -euo pipefail
ulimit -c 0
d=$(cd "$(dirname "$0")" && pwd)
base=$(cd "${1:?usage: run.sh path-to-the-pinned-firmware-source}" && pwd)
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
export TMPDIR="$t"
cd "$base"
printf '%s\n' '887a8c25d3e24e74b961d365f4109953dc2a43785292f120975a5907890c4d9a  firmware/src/dsp/s1c/s1c.c' | sha256sum -c -
"${CC:-cc}" -pipe -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections \
 -DTEST_BAD=${TEST_BAD:-0} -DX0X_HOST=1 -DX0X_S1C=1 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_WORK_SPLIT=1 \
 @"$d/flags" -Ifirmware/src -Ifirmware/src/dsp/s1c -include firmware/src/dsp/s1c/s1c_config.h \
 "$d/check.c" -Wl,--gc-sections -lm -o "$t/check"
"$t/check"
