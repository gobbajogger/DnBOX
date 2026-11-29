#include <assert.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include "ui_stage_rle.h"

static uint16_t src[240 * 69], dst[240 * 69];
static uint8_t enc[6240];
int main(void)
{
    uint32_t seed = 92314;
    unsigned hits = 0, rejects = 0;
    for (unsigned s = 0; s < 600; ++s) {
        uint16_t p = 0;
        size_t max = s < 3 ? sizeof enc : (s % 71 == 0 ? 2 : sizeof enc);
        for (size_t i = 0; i < sizeof src / sizeof *src; ++i) {
            seed = seed * 1664525u + 1013904223u;
            if (s > 0 && (s < 3 || (seed >> 24) < (s % 256)))
                p = (uint16_t)(seed >> 8);
            src[i] = p;
        }
        if (s >= 500) {
            for (size_t i = 0; i < 240; ++i) src[i] = (uint16_t)(i + 5u);
            for (size_t i = 240; i < sizeof src / sizeof *src; ++i)
                src[i] = i % 1301u ? src[i-240] : (uint16_t)i;
        }
        memset(enc, 42, sizeof enc);
        size_t n = stage_rle_encode(src, sizeof src / sizeof *src, enc, max);
        assert(n <= max);
        if (s >= 500 && max == sizeof enc) assert(n > 0);
        if (!n) { ++rejects; continue; }
        ++hits;
        assert(stage_rle_decode(enc, n, dst, sizeof dst / sizeof *dst));
        assert(memcmp(src,dst,sizeof src)==0);
        assert(!stage_rle_decode(enc, n - 1, dst, sizeof dst / sizeof *dst));
    }
    assert(hits > 5 && rejects > 100);
    printf("%u lossless round trips, %u bounded fallbacks\n", hits, rejects);
}
