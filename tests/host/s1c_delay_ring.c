/* SPDX-License-Identifier: GPL-3.0-only */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include "../../firmware/src/dsp/s1c/s1c.c"

/* Use a remainder to get the old tap independently of the production bulk
 * wrap. A tiny negative remainder can round to len on the final addition. */
static float reference_pos(int w, float delay, int len)
{
    float pos = (float)w - delay;
    if (pos < 0.0f) {
        pos = fmodf(pos, (float)len);
        pos = pos == 0.0f ? 0.0f : pos + (float)len;
    }
    return pos;
}

static float reference_read(const int16_t *ring, int len, float pos)
{
    int i = (int)pos;
    float fraction = pos - (float)i;
    int j = (i + 1) % len;
    return h16_get((uint16_t)ring[i]) * (1.0f - fraction) +
           h16_get((uint16_t)ring[j]) * fraction;
}

enum { MAX_LEN = 512 };
static unsigned endpoints, valid_ticks;

static void check(int len, int w, float delay)
{
    static const int16_t samples[] = {0, INT16_MIN, 1, -32767, 0x7bff, -1025, 0x4000, -16384};
    float pos = reference_pos(w, delay, len);
    int endpoint = pos == (float)len;
    if (endpoint) {
        ++endpoints;
        pos = 0.0f;
    }

    for (int channel = 0; channel < 2; ++channel) {
        /* Two extra physical words make even the original broken read defined.
         * For an endpoint, both copies have identical samples inside the ring
         * and different values immediately beyond it. */
        int16_t actual[MAX_LEN + 2], expected[MAX_LEN + 2];
        size_t bytes = ((size_t)len + 2) * sizeof actual[0];
        for (int i = 0; i < len; ++i)
            actual[i] = samples[(i + w + (endpoint ? 0 : 3 * channel)) % 8];
        actual[len] = channel ? -1025 : 0x7bff;
        actual[len + 1] = channel ? -16384 : 0x4000;
        memcpy(expected, actual, bytes);
        s1c_dline line = {.buf = actual, .len = len, .w = w, .prev = channel && !endpoint ? -0.5f : 0.25f};
        float input = channel && !endpoint ? -0.0f : 0.625f;
        float feedback = -0.75f;
        float want_read = reference_read(expected, len, pos);
        float got_read = xl_read(&line, delay);
        expected[w] = (int16_t)h16_put(input + line.prev * feedback);
        float want_tick = reference_read(expected, len, pos);
        float got_tick = xl_tick(&line, input, delay, feedback);
        if (memcmp(&got_read, &want_read, sizeof got_read) ||
            memcmp(&got_tick, &want_tick, sizeof got_tick) ||
            memcmp(&line.prev, &want_tick, sizeof line.prev) ||
            line.w != (w + 1) % len || memcmp(actual, expected, bytes)) {
            fprintf(stderr, "delay ring len=%d w=%d delay=%a endpoint=%d channel=%d "
                    "read=%a expected=%a tick=%a expected=%a\n",
                    len, w, delay, endpoint, channel, got_read, want_read, got_tick, want_tick);
            exit(1);
        }
        if (!endpoint) ++valid_ticks;
    }
}

int main(void)
{
    const int lengths[] = {16, 32, 48, 256, MAX_LEN};
    check(256, 33, nextafterf(33.0f, INFINITY));
    for (unsigned k = 0; k < sizeof lengths / sizeof lengths[0]; ++k) {
        int len = lengths[k];
        for (int w = 0; w < len; ++w) {
            float taps[] = {-0.0f, 0, 1, w, w + 1, len, len + w, 2 * len + w,
                            7350, 14700, 220500, 441000};
            for (unsigned i = 0; i < sizeof taps / sizeof taps[0]; ++i) {
                check(len, w, taps[i]);
                if (taps[i] > 0.0f) check(len, w, nextafterf(taps[i], 0.0f));
                check(len, w, nextafterf(taps[i], INFINITY));
            }
        }
    }
    printf("%u rounded endpoints and %u valid stereo-channel ticks passed\n", endpoints, valid_ticks);
    return endpoints && valid_ticks ? 0 : 1;
}
