#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
set -eu
cd "$(dirname "$0")/../.."
OUT=${OUT:-build/host/actual-clip-keys}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
export OUT
SRC=firmware/src sh tests/host/smk_clip_knob_test.sh --extract-only
python3 tools/gen_font.py "$OUT/felucca_font.h"
python3 tests/host/prepare_clip_keys_render.py "$OUT"
compile() {
    ${CC:-cc} '-DSMK_MODEL="SMK-37 Pro"' -std=gnu99 -O1 -Ifirmware/src -Ifirmware/src/app -Ifirmware/hal -I"$OUT" tests/host/ui_clip_keys_render_test.c firmware/src/app/smk_clip_arp_share.c -lm "$@"
}
compile -o "$OUT/render"
compile -DX0X_UI_SMALL_CANVAS=1 -o "$OUT/render-bands"
(cd "$OUT" && ./render)
mkdir -p "$OUT/bands" "$OUT/light" "$OUT/light/bands"
(cd "$OUT/bands" && ../render-bands)
(cd "$OUT/light" && CLIP_KEYS_LIGHT=1 ../render)
(cd "$OUT/light/bands" && CLIP_KEYS_LIGHT=1 ../../render-bands)
for dir in "$OUT" "$OUT/light"; do
    for frame in "$dir"/*.rgb565be; do
        cmp "$frame" "$dir/bands/${frame##*/}"
    done
done
echo 'PASS Clip Keys full-frame and production-band pixels match in both palettes'
