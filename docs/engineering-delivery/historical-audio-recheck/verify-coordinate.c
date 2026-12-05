#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

static uint64_t checked;
static void check(uint32_t fold) {
    float x = (float)fold;
    volatile float mul = x * 0x1p-22f;
    float ordinary = mul - 256.0f;
    float fused = fmaf(x, 0x1p-22f, -256.0f);
    uint32_t a, b;
    memcpy(&a, &ordinary, sizeof a);
    memcpy(&b, &fused, sizeof b);
    if (a != b) {
        fprintf(stderr, "%u: %08x != %08x\n", fold, a, b);
        abort();
    }
    ++checked;
}

int main(void) {
    /* fold is always in [0, INT32_MAX]. Check every binary32 value the cast
     * can actually produce, including the rounded endpoint 2^31. */
    for (uint32_t i = 0; i < (1u << 24); ++i) check(i);
    for (unsigned e = 24; e <= 30; ++e) {
        uint32_t start = 1u << e, step = 1u << (e - 23);
        for (uint32_t i = start; i < (start << 1); i += step) check(i);
    }
    check(0x7fffffffu);
    printf("all %llu reachable binary32 coordinates match exactly\n", (unsigned long long)checked);
}
