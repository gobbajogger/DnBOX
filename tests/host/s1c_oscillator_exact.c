/* SPDX-License-Identifier: GPL-3.0-only */
/* Compare the optimized oscillator with the unshortened shape interpolation.
 * Include the engine TU so this test can call its private per-sample routine. */
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include "../../firmware/src/dsp/s1c/s1c.c"

static uint32_t rng = 0x534f4e45u;
static unsigned morph_checks;

static uint32_t draw(void)
{
    rng = rng * 1664525u + 1013904223u;
    return rng;
}

static uint32_t float_bits(float x)
{
    uint32_t value;
    memcpy(&value, &x, sizeof value);
    return value;
}

static void check_morph(uint32_t phase, float dt, int k, float fraction, int bandlimit)
{
    const float t = (float)phase * (1.0f / Q32);
    const uint32_t step = draw();
    const uint32_t next = phase + step;
    float reference = shape(k, t, dt, bandlimit);
    if (fraction > 0.0f)
        reference += fraction * (shape(k + 1, t, dt, bandlimit) - reference);
    const float actual = morph_step(&phase, dt, k, fraction, bandlimit, step);
    if (phase != next || float_bits(reference) != float_bits(actual)) {
        fprintf(stderr, "morph phase=%08" PRIx32 " dt=%a k=%d blend=%a BLEP=%d got=%a expected=%a\n",
                next-step, (double)dt, k, (double)fraction, bandlimit, (double)actual, (double)reference);
        exit(1);
    }
    ++morph_checks;
}

static uint64_t sine_hash(int prepared)
{
    static const unsigned edges[] = {0, 1, 0x7fffff, 0x800000, 0x800001, 0xfffffe, 0xffffff};
    uint64_t h = UINT64_C(14695981039346656037);
    for (unsigned bin = 0; bin < 256; ++bin) {
        for (unsigned j = 0; ; ++j) {
            const unsigned edge_count = sizeof edges / sizeof edges[0];
            const unsigned offset = j < edge_count ? edges[j] : (j-edge_count) * 4093u;
            if (offset > 0xffffffu) break;
            const uint32_t phase = (bin << 24) | offset;
            const uint32_t value = float_bits(s1u_sin(phase));
            if (prepared && value != float_bits(s1u_sin_ready(phase))) {
                fprintf(stderr, "prepared sine mismatch at %08" PRIx32 "\n", phase);
                exit(1);
            }
            h = (h ^ value) * UINT64_C(1099511628211);
        }
    }
    return h;
}

int main(void)
{
    static const float increments[] = {0.0f, -0.0f, 0x1p-30f, 0x1p-7f, 0x1.fffffep-7f, 0x1p-6f,
                                      0x1.000002p-6f, 0x1p-5f, 0.125f, 0.25f, 0.5f};
    static const float fractions[] = {0.0f, -0.0f, 0x1p-149f, 0.125f, 0.5f, 0.99999994f, 1.0f};
    for (unsigned bin = 0; bin < 32; ++bin)
        for (int d = -1024; d <= 1024; d += 19)
            for (int k = 0; k < 3; ++k)
                for (int bl = 0; bl < 2; ++bl)
                    for (unsigned f = 0; f < sizeof fractions / sizeof fractions[0]; ++f)
                        for (unsigned i = 0; i < sizeof increments / sizeof increments[0]; ++i)
                            check_morph((bin << 27) + (uint32_t)d, increments[i], k, fractions[f], bl);
    for (unsigned i = 0; i < 3000000; ++i) {
        const uint32_t phase = draw();
        const float dt = (float)(draw() >> 8) * 0x1p-24f * (i % 2 ? 0.5f : 0.015625f);
        const unsigned k = draw() % 3;
        const float fraction = (float)(draw() >> 8) * 0x1p-24f;
        check_morph(phase, dt, k, fraction, (i >> 1) & 1);
    }
    /* Also hit the exact Q32 boundary and its immediate predecessor/successor. */
    for (unsigned bin = 0; bin < 32; ++bin)
        for (int delta = -1; delta <= 1; ++delta)
            for (int k = 0; k < 3; ++k)
                check_morph((bin << 27) + (uint32_t)delta, 0x1p-6f, k, 0.5f, 1);
    const uint64_t cold = sine_hash(0);
    s1u_sine_prepare();
    const uint64_t ready = sine_hash(1);
    printf("%u exact morph outputs, sine hashes %016" PRIx64 " and %016" PRIx64 "\n", morph_checks, cold, ready);
    /* Recorded independently against the original exactroom table and interpolation. */
    return cold != UINT64_C(0x55d49211f419bfe5) || ready != cold;
}
