#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
out=${1:-build/host/synthone-mod-factory}
mkdir -p "$out"
export X0X_S1C=1 X0X_SYNTHONE_PATCH=1
sh host/build_host.sh --generate-only > "$out/assets.log" 2>&1
. tests/host/original_build.sh
backends=$(python3 -c 'import tools.build as b; print(" ".join(b.ORIGINAL_SYNTH_BACKENDS))')
${CC:-cc} -std=c11 -O1 -ffunction-sections -fdata-sections -DX0X_HOST -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 \
    -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen \
    $ORIGINAL_FLAGS ${SAN_FLAGS:-} tests/host/synthone_mod_factory_test.c $backends -Wl,--gc-sections -lm -o "$out/test"
python3 tests/host/synthone_mod_factory_test.py --binary "$out/test" --out "$out"
