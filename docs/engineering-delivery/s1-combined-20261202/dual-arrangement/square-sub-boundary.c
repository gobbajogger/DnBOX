/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include "dsp/s1c/s1u.h"

int main(void)
{
#if DNBOX_DIAG_S1_SINE_RAM
    s1u_sin_init();
#endif
    static const uint32_t bases[] = {0, 0x7f000000u, 0x80000000u, 0xff000000u};
    for (unsigned i = 1; i < 128; ++i) assert(s1u_sin_table[i] > 0.0f);
    for (unsigned i = 129; i < 256; ++i) assert(s1u_sin_table[i] < 0.0f);
    for (unsigned k = 0; k < sizeof bases / sizeof bases[0]; ++k)
        for (uint32_t i = 0; i < (1u << 24); ++i) {
            uint32_t p = bases[k] + i;
            assert((s1u_sin_inline(p) > 0.0f) ==
                   (p - 1u < UINT32_C(0x7fffffff)));
        }
    puts("67,108,864 square-sub crossing predicates match");
}
