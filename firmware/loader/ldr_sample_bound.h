/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef LDR_SAMPLE_BOUND_H
#define LDR_SAMPLE_BOUND_H
#include <stdint.h>

/* Active sample headers must fit before any sector write. Unrecognized
 * format is not proof that an occupied active slot is empty. */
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

/* Match editor.c's ed_smp_backup_present exactly. Only those recovery
 * headers can be restored; length or CRC validity must not make one absent.
 * Admission never clears or repairs a shadow. Update-record cleanup is separate. */
static int ldr_shadow_header_fits(const uint8_t h[32], uint32_t capacity)
{
    if (h[0] != 'F' || h[1] != 'S' || h[2] != 'M' || h[3] != 'P' ||
        h[4] != 1u || h[5] || !h[6] || h[6] > 16u)
        return 1;
    return ldr_sample_header_fits(h, capacity);
}
#endif
