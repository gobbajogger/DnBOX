#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Production Clip Grid and Clip Keys on both canvas configurations, through LCD output.
set -eu
cd "$(dirname "$0")/../.."
OUT=${CK_CANVAS_OUT:-${SMC_UI_OUT:-build/host/clip-canvas}}
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
python3 - "$OUT" <<'PY'
import hashlib
import json
from pathlib import Path
import sys

out = Path(sys.argv[1])
source = Path('firmware/src/app/main_fm1.c')
main = source.read_text()

def section(start, end):
    assert main.count(start) == main.count(end) == 1, (start, end)
    begin = main.index(start)
    return main[begin:main.index(end, begin)]

# Keep the entire conditional grid implementation, including its type/prototype
# and closing directives. Extract the read-only render dependencies unchanged.
ck = section('/* --------------------------------------------- clip mode keybed',
             '/* every main loop pass')
types = ck[ck.index('typedef struct {'):ck.index('static uint8_t ck_oct_buttons')]
parts = [
    section('static volatile uint8_t apc_led_velocity', 'static volatile uint8_t apc_layout_locked'),
    section('static volatile uint8_t apc_link_host;', 'static void apc_own('),
    section('uint8_t smk_apc_transport_led_state(', '/* Clip grid on the LCD'),
    section('/* Clip grid on the LCD', '/* Called from the USB interrupt (usb_poll, 2 kHz).'),
    types,
    section('#define CK_BASE ck_t', '/* HUMAN timing:'),
    section('CK_FN static uint32_t ck_key_notes(', 'CK_FN static void ck_arp_stop_note('),
    section('uint8_t smk_ck_knobs_owned(', '/* Set field f to v.'),
    section('CK_FN static const char *ck_val_txt(', '/* SMC encoders edit'),
    section('/* ------- clip mode screen:', '/* every main loop pass'),
]
# The broader APC link lifecycle is hardware-facing. Only include its two UI reads.
transport = parts[2]
for name in ('smk_apc_transport_led_state', 'smk_clip_mode_on'):
    assert transport.count('uint8_t ' + name + '(') == 1
    start = transport.index('uint8_t ' + name + '(')
    if name == 'smk_apc_transport_led_state':
        parts[2] = ''
    parts[2] += transport[start:transport.index('\n}', start) + 3] + '\n'
render = '\n'.join(parts)
(out/'clip_canvas_source.inc').write_text(render)
paths = [source, Path('firmware/src/app/ui.c'), Path('firmware/src/app/canvas_tape_replay.h'),
         Path('firmware/src/gfx.c'), Path('host/x0x_host.c'), Path('tests/host/ui_clip_canvas_test.sh'),
         Path('tests/host/ui_clip_canvas_test.c')]
(out/'provenance.json').write_text(json.dumps({
    'inputs': {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
    'extractionSHA256': hashlib.sha256(render.encode()).hexdigest(),
    'scope': 'Host execution of firmware LCD composition and stock canvas flags. Fixture sets hardware input state and collects lcd_blit pixels.'
}, indent=2)+'\n')
PY
sh host/build_host.sh --generate-only > "$OUT/generate.log" 2>&1 || { cat "$OUT/generate.log"; exit 1; }
. tests/host/original_build.sh
for renderer in host tape; do
    defs=''
    if [ "$renderer" = tape ]; then
        defs='-DX0X_UI_SMALL_CANVAS=1 -DX0X_CANVAS_TAPE=1 -DX0X_CANVAS_TAPE_FINAL=1 -DDNBOX_UI_TAPE_THIN_RASTER=1 -DDNBOX_UI_TAPE_DMA_OVERLAY=1'
    fi
    mkdir -p "$OUT/$renderer"
    # shellcheck disable=SC2086
    ${CC:-cc} -O1 -g -std=gnu99 -Wall -Wextra -Wno-unused-function -Wno-unused-parameter \
        -DX0X_HOST -DX0X_SMK_CAPTIONS=1 $defs ${SAN_FLAGS:-} \
        -Ifirmware/src -Ifirmware/src/app -Ifirmware/src/dsp -Ibuild/gen -I"$OUT" \
        tests/host/ui_clip_canvas_test.c $ORIGINAL_FLAGS $ORIGINAL_SOURCES -lm -o "$OUT/$renderer/test" \
        > "$OUT/$renderer/compile.log" 2>&1 || { cat "$OUT/$renderer/compile.log"; exit 1; }
    (cd "$OUT/$renderer" && ./test > checks.log 2>&1) || { cat "$OUT/$renderer/checks.log"; exit 1; }
    cat "$OUT/$renderer/checks.log"
done
for raster in "$OUT/tape"/*.rgb565be; do
    cmp "$raster" "$OUT/host/$(basename "$raster")"
done
printf '%s\n' 'PASS all matched Clip Grid and Clip Keys LCD framebuffers agree across host and production tape'
