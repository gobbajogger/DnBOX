#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#ifndef MUTANT
#define MUTANT 0
#endif
typedef unsigned __int128 wide;
typedef __int128 signed_wide;
static uint64_t state_rng = UINT64_C(0x4dd273e981b05ca7);
static uint64_t counts[3], wraps[3], overlaps[3], adjacent[3];

static uint64_t random_word(void)
{
    uint64_t x = state_rng;
    x ^= x >> 12; x ^= x << 25; x ^= x >> 27;
    state_rng = x;
    return x * UINT64_C(2685821657736338717);
}

static int previous(unsigned bits, uint64_t state, uint64_t out, uint64_t size, uint64_t length)
{
    if (bits == 32) {
        uint32_t a = (uint32_t)state, b = (uint32_t)out;
        return (uint32_t)(b - a) >= size && (uint32_t)(a - b) >= length;
    }
    if (bits == 64)
        return out - state >= size && state - out >= length;
    return (uint8_t)(out - state) >= size && (uint8_t)(state - out) >= length;
}

static int proposed(unsigned bits, uint64_t state, uint64_t out, uint64_t size, uint64_t length)
{
    const uint64_t pad = length - (MUTANT == 1 ? 0 : 1);
    uint64_t shifted, bound = size + pad;
    if (bits == 32) {
        uint32_t a = (uint32_t)state, b = (uint32_t)out, p = (uint32_t)pad;
        if (MUTANT == 3) shifted = (uint64_t)(uint32_t)(b - a) + p;
        else { uint32_t base = a - p; shifted = (uint32_t)(b - base); }
    } else if (bits == 64) { uint64_t base = state - pad; shifted = out - base; }
    else shifted = (uint8_t)(out - state + pad);
    return MUTANT == 2 ? shifted > bound : shifted >= bound;
}

static void one(unsigned bits, uint64_t state, uint64_t out, uint64_t size, uint64_t length)
{
    const wide end = (wide)1 << bits;
    if (!size || !length || (wide)size + length - 1 >= end ||
        (wide)state + size > end || (wide)out + length > end) abort();
    const int want = (wide)out + length <= state || (wide)state + size <= out;
    int old = previous(bits, state, out, size, length);
    int got = proposed(bits, state, out, size, length);
    unsigned slot = bits == 8 ? 0 : bits == 32 ? 1 : 2;
    ++counts[slot];
    wraps[slot] += out < state;
    overlaps[slot] += !want;
    adjacent[slot] += (wide)out + length == state || (wide)state + size == out;
    if (old != want || got != want) {
        printf("{\"status\":\"MISMATCH\",\"mutant\":%d,\"bits\":%u,\"state\":\"%016" PRIx64
               "\",\"out\":\"%016" PRIx64 "\",\"size\":%" PRIu64 ",\"length\":%" PRIu64
               ",\"reference\":%d,\"previous\":%d,\"proposed\":%d}\n",
               MUTANT, bits, state, out, size, length, want, old, got);
        exit(3);
    }
}

static void directed(unsigned bits)
{
    const wide end = (wide)1 << bits;
    static const unsigned sizes[] = {1, 2, 3, 4, 7, 8, 63, 64, 127, 128,
                                    256, 512, 1024, 2048, 4096, 8192, 65536};
    for (unsigned n = 1; n <= 256; ++n) {
        uint64_t length = 4u * n;
        for (unsigned j = 0; j < sizeof sizes / sizeof *sizes; ++j) {
            uint64_t size = sizes[j];
            uint64_t starts[] = {0, 1, 2, 3, 4, 8, 1024, UINT64_C(0x100000),
                (uint64_t)(end / 2 - 1), (uint64_t)(end / 2), (uint64_t)(end / 2 + 1),
                (uint64_t)(end - size - 4), (uint64_t)(end - size)};
            for (unsigned k = 0; k < sizeof starts / sizeof *starts; ++k) {
                uint64_t state = starts[k];
                int64_t offsets[] = {-(int64_t)length - 1, -(int64_t)length,
                    -(int64_t)length + 1, -1, 0, 1, (int64_t)size - 1,
                    (int64_t)size, (int64_t)size + 1};
                for (unsigned q = 0; q < sizeof offsets / sizeof *offsets; ++q) {
                    signed_wide address = (signed_wide)state + offsets[q];
                    if (address < 0 || (wide)address + length > end) continue;
                    one(bits, state, (uint64_t)address, size, length);
                }
            }
        }
    }
    for (unsigned i = 0; i < 1000000; ++i) {
        uint64_t size = 1u + random_word() % 16384u;
        uint64_t length = 4u * (1u + random_word() % 256u);
        uint64_t state = (uint64_t)((wide)random_word() % (end - size + 1));
        uint64_t out = (uint64_t)((wide)random_word() % (end - length + 1));
        one(bits, state, out, size, length);
    }
}

int main(void)
{
    for (uint32_t n = 0; n < 1025; ++n)
        if ((n - 1u < 256u) != (n >= 1 && n <= 256)) return 4;
    if ((UINT32_MAX - 1u < 256u) || (UINT32_C(0x80000000) - 1u < 256u)) return 4;
    for (unsigned size = 1; size <= 16; ++size)
        for (unsigned length = 4; length <= 16; length += 4)
            for (unsigned state = 0; state + size <= 256; ++state)
                for (unsigned out = 0; out + length <= 256; ++out)
                    one(8, state, out, size, length);
    directed(32); directed(64);
    printf("{\"status\":\"PASS\",\"mutant\":%d,\"domains\":[", MUTANT);
    for (unsigned i = 0; i < 3; ++i)
        printf("%s{\"bits\":%u,\"cases\":%" PRIu64 ",\"wrapped_subtractions\":%" PRIu64
               ",\"overlaps\":%" PRIu64 ",\"adjacent\":%" PRIu64 "}", i ? "," : "",
               i == 0 ? 8 : i == 1 ? 32 : 64, counts[i], wraps[i], overlaps[i], adjacent[i]);
    puts("]}");
    return 0;
}
