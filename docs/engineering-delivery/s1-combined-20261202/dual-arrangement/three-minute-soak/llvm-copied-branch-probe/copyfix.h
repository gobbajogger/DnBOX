/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef DNBOX_COPYFIX_H
#define DNBOX_COPYFIX_H
#include <stdint.h>
#define DNBOX_COPYFIX_MAGIC UINT32_C(0x58494644)

static uint32_t dnbox_fix_crc(const uint32_t *v, uint32_t n)
{
    uint32_t c=0xffffffffu;
    for (uint32_t i=0;i<n;++i) {
        if (i==3u) continue;
        uint32_t w=v[i];
        for (unsigned bit=0;bit<32;++bit) {
            uint32_t l=(c^w)&1u;
            c >>= 1;
            if (l) c^=0xedb88320u;
            w >>= 1;
        }
    }
    return c^0xffffffffu;
}

/* Validate all records in this copy before writing any. The wrapper verifies
 * destinations and instruction boundaries against the final linked ELF.
 * Called before guard bounds/csync publication, never from render or IRQ. */
static int dnbox_fix_copy(volatile uint16_t *ram, uint32_t begin, uint32_t end,
                          const uint32_t *table, uint32_t words, unsigned lease)
{
    if (lease > 1u || words < 4u || table[0] != DNBOX_COPYFIX_MAGIC ||
        ((begin | end) & 1u) || begin > end)
        return 0;
    uint32_t room = (words - 4u) / 3u, permanent=table[1], extra=table[2];
    if (!permanent || !extra || permanent > room || extra > room - permanent)
        return 0;
    if (table[3] != dnbox_fix_crc(table,4u+3u*(permanent+extra)))
        return 0;
    const uint32_t *start = table + 4u + (lease ? 3u * permanent : 0u);
    uint32_t n = lease ? extra : permanent, prior=begin;
    for (uint32_t i=0; i<n; ++i) {
        uint32_t off=start[3u*i], old=start[3u*i+1u], change=start[3u*i+2u];
        uint32_t op=old & 0xffc0u;
        if ((off & 1u) || off < prior || off > end || end - off < 4u ||
            (op != 0xea80u && op != 0xeac0u) || (change & 0xffc0u) != op)
            return 0;
        if (ram[off/2u] != (old & 0xffffu) || ram[off/2u+1u] != (old >> 16))
            return 0;
        prior=off+4u;
    }
    for (uint32_t i=0; i<n; ++i) {
        uint32_t half=start[3u*i]/2u, w=start[3u*i+2u];
        ram[half]=(uint16_t)w;
        ram[half+1u]=(uint16_t)(w >> 16);
    }
    return 1;
}
#endif

