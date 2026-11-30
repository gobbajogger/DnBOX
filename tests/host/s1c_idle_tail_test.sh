#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
out=${S1_TAIL_OUT:-$(mktemp -d "${TMPDIR:-/tmp}/s1c-idle-tail.XXXXXX")}
mkdir -p "$out"
if [ -z "${S1_TAIL_OUT:-}" ]; then trap 'rm -rf "$out"' EXIT HUP INT TERM; fi
if [ -z "${S1_PACK:-}" ]; then
    S1_PACK="$out/factory.pack"
    python3 tools/pack_synthone_factory.py "$S1_PACK"
fi
tail_source=${S1_TAIL_SOURCE:-dsp/s1c/s1c.c}
build() {
    ${CC:-cc} -std=c11 -O2 -fno-fast-math -ffp-contract=off -ffunction-sections -fdata-sections \
        ${S1_TAIL_DEFS:-} -DX0X_S1C=1 -DDNBOX_S1_SKIP_FIXED=1 -DDNBOX_S1_SILENT_ADVANCE="$1" \
        "-DS1_TAIL_SOURCE=\"$tail_source\"" -Ifirmware/src -include firmware/src/dsp/s1c/s1c_config.h \
        tests/host/s1c_idle_tail_test.c firmware/src/app/s1c_part.c firmware/src/dsp/s1pack/s1pack.c \
        firmware/src/dsp/s1c/s1c_front.c firmware/src/dsp/s1c/s1u.c \
        -Wl,--gc-sections -lm -o "$out/$2"
}
build 0 reference
build 1 candidate
"$out/reference" "$S1_PACK" "$out/reference.bin" "$out/seeds.bin" 0
"$out/candidate" "$S1_PACK" "$out/candidate.bin" "$out/seeds.bin" 1
cmp "$out/reference.bin" "$out/candidate.bin"
sha256sum "$out/candidate.bin"
