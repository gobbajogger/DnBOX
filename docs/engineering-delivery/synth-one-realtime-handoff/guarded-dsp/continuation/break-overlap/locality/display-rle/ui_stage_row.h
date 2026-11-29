/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef DNBOX_UI_STAGE_RLE_H
#define DNBOX_UI_STAGE_RLE_H
#include <stddef.h>
#include <stdint.h>
#define STAGE_ROW 240u
/* One run is 1–127 pixels; the high bit copies the preceding row.
 * The caller retains the original LZ path for dense bands. */
static size_t stage_rle_encode(const uint16_t *src, size_t n, uint8_t *out, size_t cap)
{
    size_t start = 0, w = 0;
    while (start < n) {
        const size_t remaining = n - start;
        const size_t columns = remaining < STAGE_ROW ? remaining : STAGE_ROW;
        const uint16_t *row = src + start;
        const uint16_t *previous = start ? row - STAGE_ROW : 0;
        size_t x = 0;
        while (x < columns) {
            const uint16_t color = row[x];
            size_t bound = columns - x;
            if (bound > 127u) bound = 127u;
            size_t run = 1;
            if (previous && previous[x] == color) {
                while (run < bound && previous[x + run] == row[x + run]) ++run;
                if (cap == w) return 0;
                out[w++] = (uint8_t)(0x80u | run);
            } else {
                while (run < bound && row[x + run] == color) ++run;
                if (cap - w < 3u) return 0;
                out[w++] = (uint8_t)run;
                out[w++] = (uint8_t)color;
                out[w++] = (uint8_t)(color >> 8);
            }
            x += run;
        }
        start += columns;
    }
    return w;
}
static int stage_rle_decode(const uint8_t *src, size_t n, uint16_t *out, size_t cap)
{
    size_t i = 0, start = 0;
    while (start < cap) {
        const size_t remaining = cap - start;
        const size_t columns = remaining < STAGE_ROW ? remaining : STAGE_ROW;
        uint16_t *row = out + start;
        size_t x = 0;
        while (x < columns) {
            if (i == n) return 0;
            const uint8_t tag = src[i++];
            const size_t run = tag & 127u;
            if (!run || run > columns - x) return 0;
            if (tag & 0x80u) {
                if (!start) return 0;
                const uint16_t *previous = row - STAGE_ROW;
                for (size_t k = 0; k < run; ++k) row[x + k] = previous[x + k];
            } else {
                if (n - i < 2u) return 0;
                const uint16_t color = (uint16_t)(src[i] | (uint16_t)src[i + 1] << 8);
                i += 2;
                for (size_t k = 0; k < run; ++k) row[x + k] = color;
            }
            x += run;
        }
        start += columns;
    }
    return i == n;
}
#endif
