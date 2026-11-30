#!/bin/sh
# Measure real raster rows while keeping the target renderer free of test hooks.
set -eu
cd "$(dirname "$0")/../.."
out=${SMC_UI_OUT:-build/host/ui-playback-raster}
mkdir -p "$out"
out=$(cd "$out" && pwd)
cp firmware/src/app/ui.c "$out/ui.c"
cat > "$out/canvas_tape_replay.h" <<HEADER
static void counted_raster_begin(uint32_t width, uint32_t rows, uint16_t bg)
{
    raster_rows += rows;
    cv_begin(width, rows, bg);
}
static void test_lcd_emit(void *context, const uint16_t *pixels, uint32_t stride,
                          uint32_t x, uint32_t y, uint32_t width, uint32_t height)
{
    const cv_lcd_pos_t *pos = context;
    if (key_during_lower_band && pos->y >= MAIN_Y + BAND_H && pos->y < KNOB_Y) {
        key_during_lower_band = 0;
        ++now_ms;
        held_btn = 1u << B_HOME;
    }
    cv_lcd_emit(context, pixels, stride, x, y, width, height);
}
#define cv_lcd_emit test_lcd_emit
#define cv_begin counted_raster_begin
#include "$PWD/firmware/src/app/canvas_tape_replay.h"
#undef cv_begin
#undef cv_lcd_emit
HEADER
export SMC_UI_OUT="$out"
export SMC_UI_TEST_FILE=tests/host/ui_playback_raster_test.c
X0X_HOST_DEFS="${X0X_HOST_DEFS:-} -DX0X_HOST_UI_SOURCE=\"$out/ui.c\" -DX0X_UI_SMALL_CANVAS=1 -DX0X_CANVAS_TAPE=1 -DX0X_CANVAS_TAPE_FINAL=1 -DDNBOX_UI_TAPE_THIN_RASTER=1 -DDNBOX_UI_TAPE_DMA_OVERLAY=1"
export X0X_HOST_DEFS
sh tests/host/smc_ui_test.sh
"$out/test" warm > "$out/warm-frames.txt"
"$out/test" force > "$out/forced-frames.txt"
diff -u "$out/forced-frames.txt" "$out/warm-frames.txt"
echo "PASS 300 playback framebuffers match forced repaint"
