/* SPDX-License-Identifier: GPL-3.0-only */
/* The hash-pinned original tables are the independent coefficient oracle. */
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "chicago_modulation.h"
#include "modulation_private.h"

static unsigned checks;
#define REQUIRE(c) do { ++checks; if (!(c)) { \
    fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #c); return 1; \
} } while (0)

int main(void)
{
    int16_t left[1024], right[1024], saved_left[1024], saved_right[1024];
    original_chicago_chorus state;
    REQUIRE(original_chicago_chorus_init(&state, left, right));
    /* Distinct live state and histories must survive every control edit. */
    state.speed = 91; state.feedback = 123; state.wet = 456;
    state.feedback_acc = 98234; state.wet_acc = 34567;
    state.phase = 789012; state.modulator[0] = -67; state.modulator[1] = 81;
    state.head = 837; state.activity = 255;
    for (unsigned i = 0; i < 1024; ++i) {
        left[i] = (int16_t)(i * 17u); right[i] = (int16_t)-(int)i;
    }
    memcpy(saved_left, left, sizeof left); memcpy(saved_right, right, sizeof right);

    for (unsigned speed = 0; speed < 128; ++speed) {
        for (unsigned amount = 0; amount < 128; ++amount) {
            state.dirty = 0;
            original_chicago_chorus expected = state;
            expected.edit1 = (uint8_t)speed;
            expected.pending_speed = mod_speed[speed];
            expected.pending_feedback = mod_feedback[state.edit2];
            expected.pending_wet = mod_wet[state.edit2];
            expected.dirty = 1;
            REQUIRE(original_chicago_chorus_set(&state, 2, speed));
            REQUIRE(!memcmp(&state, &expected, sizeof state));

            state.dirty = 0;
            expected = state;
            expected.edit2 = (uint8_t)amount;
            expected.pending_speed = mod_speed[speed];
            expected.pending_feedback = mod_feedback[amount];
            expected.pending_wet = mod_wet[amount];
            expected.dirty = 1;
            REQUIRE(original_chicago_chorus_set(&state, 3, amount));
            if (state.pending_feedback != mod_feedback[amount] || state.pending_wet != mod_wet[amount])
                fprintf(stderr, "amount=%u feedback=%d expected=%d wet=%d expected=%d\n", amount,
                        state.pending_feedback, mod_feedback[amount], state.pending_wet, mod_wet[amount]);
            REQUIRE(!memcmp(&state, &expected, sizeof state));
            REQUIRE(!memcmp(left, saved_left, sizeof left));
            REQUIRE(!memcmp(right, saved_right, sizeof right));
        }
    }

    static const unsigned invalid[][2] = {{0, 0}, {1, 64}, {4, 127}, {UINT_MAX, 0},
                                         {2, 128}, {3, 128}, {2, UINT_MAX}, {3, UINT_MAX}};
    for (unsigned i = 0; i < sizeof invalid / sizeof *invalid; ++i) {
        original_chicago_chorus before = state;
        REQUIRE(!original_chicago_chorus_set(&state, invalid[i][0], invalid[i][1]));
        REQUIRE(!memcmp(&state, &before, sizeof state));
    }
    REQUIRE(!original_chicago_chorus_set(0, 3, 127));
    printf("PASS modulation controls: %u checks, all 16384 edit pairs; pinned integer coefficients, pending state, histories and invalid inputs\n", checks);
    return 0;
}
