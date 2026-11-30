/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef LDR_SAMPLE_BOUND_H
#define LDR_SAMPLE_BOUND_H
#include <stdint.h>

/* The loader reads the active and recovery headers before any sector write.
 * Unrecognized format is not proof that an occupied slot is empty. */
static int ldr_sample_header_fits(const uint8_t h[32], uint32_t capacity)
{
    unsigned i;
    for (i = 0; i < 32u && h[i] == 255u; ++i) {}
    if (i == 32u) return 1;
    if (h[0] != 'F' || h[1] != 'S' || h[2] != 'M' || h[3] != 'P' ||
        h[4] != 1u || h[5] || !h[6] || h[6] > 16u || capacity < 512u)
        return 0;
    uint32_t len = (uint32_t)h[16] | (uint32_t)h[17] << 8 |
                   (uint32_t)h[18] << 16 | (uint32_t)h[19] << 24;
    return len <= capacity - 512u;
}
#endif
