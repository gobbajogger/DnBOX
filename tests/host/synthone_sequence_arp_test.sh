#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Compact Synth One factory arp through real arrangement and runtime owners.
set -eu
cd "$(dirname "$0")/../.."
out=${1:-build/host/synthone-sequence-arp}
mkdir -p "$out"
sh host/build_host.sh --generate-only >"$out/assets.log" 2>&1
if [ -z "${S1_PACK:-}" ]; then
    S1_PACK="$out/s1.pack"
    python3 tools/pack_synthone_factory.py "$S1_PACK" >"$out/pack.log"
fi
export X0X_S1C=1
. tests/host/original_build.sh
${CC:-cc} -std=c11 -O1 -g -DX0X_HOST -DX0X_S1C=1 -DX0X_SYNTHONE_PATCH=1 -D_DEFAULT_SOURCE \
    -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen \
    -Wl,--wrap=original_runtime_init -Wl,--wrap=s1_part_note -Wl,--wrap=s1_part_render \
    -Wl,--wrap=juno6_note_on -Wl,--wrap=juno6_note_off \
    $ORIGINAL_FLAGS ${X0X_HOST_DEFS:-} ${SAN_FLAGS:-} tests/host/synthone_sequence_arp_test.c $ORIGINAL_SOURCES -lm -o "$out/test"
"$out/test" "$S1_PACK"
