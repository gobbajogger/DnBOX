/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "s1u.h"
int main(void)
{
    s1u_sin_init();
    for (unsigned i = 0; i < 256; ++i)
        assert(s1u_sin_delta[i] == s1u_sin_table[i+1] - s1u_sin_table[i]);
    uint32_t seed = 0;
    for (unsigned i = 0; i < (1u<<22); i++) {
        seed = seed * 1664525u + 1013904223u;
        const unsigned j = seed >> 24;
        const float f = (float)(seed & 0xFFFFFFu) * 0x1p-24f;
        const float a = s1u_sin_table[j];
        float want = fm_mac_add(a, f, s1u_sin_table[j+1]-a);
        float result = s1u_sin_inline(seed);
        assert(!memcmp(&want,&result,sizeof(float)));
    }
    puts("4,194,304 phase lookups and all 256 slope words matched");
}
