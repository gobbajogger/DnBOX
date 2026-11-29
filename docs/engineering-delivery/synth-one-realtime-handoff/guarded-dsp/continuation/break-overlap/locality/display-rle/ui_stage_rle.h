/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef DNBOX_UI_STAGE_RLE_H
#define DNBOX_UI_STAGE_RLE_H
#include <stddef.h>
#include <stdint.h>
/* Lossless flat RGB565 runs. The caller uses the original LZ encoder if the
 * exact transcript does not fit within the already allocated staging buffer. */
static size_t stage_rle_encode(const uint16_t *src, size_t n, uint8_t *out, size_t cap)
{
    size_t i = 0, w = 0;
    while (i < n) {
        const uint16_t color = src[i];
        size_t remain = n - i;
        const size_t bound = remain < 255u ? remain : 255u;
        size_t run = 1;
        while (run < bound && src[i + run] == color)
            ++run;
        if (cap - w < 3u) return 0;
        out[w++] = (uint8_t)run;
        out[w++] = (uint8_t)color;
        out[w++] = (uint8_t)(color >> 8);
        i += run;
    }
    return w;
}

static int stage_rle_decode(const uint8_t *src, size_t n, uint16_t *out, size_t cap)
{
    size_t i = 0, w = 0;
    while (n - i >= 3u) {
        size_t run = src[i++];
        const uint16_t color = (uint16_t)(src[i] | (uint16_t)src[i + 1] << 8);
        i += 2;
        if (!run || run > cap - w) return 0;
        do out[w++] = color; while (--run);
    }
    return n == i && cap == w;
}
#endif
