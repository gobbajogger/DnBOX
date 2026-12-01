/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <limits.h>
#include <stdio.h>
#include <string.h>
#include "../../experiments/original_synth/chicago_drive.h"
#include "../../experiments/original_synth/chicago_drive_private.h"

int main(void)
{
    unsigned checks = 0;
    for (unsigned value = 0; value < 128; ++value) {
        original_chicago_drive actual, expected;
        original_chicago_drive_init(&actual);
        actual.activity = 137;
        actual.previous_driven[0] = 257;
        actual.previous_nonlinear[1] = -193;
        expected = actual;
        expected.edit1 = (uint8_t)value;
        expected.target_drive = original_drive_table[value];
        assert(original_chicago_drive_set(&actual, 2, value)); ++checks;
        assert(!memcmp(&actual, &expected, sizeof actual)); ++checks;
        expected.edit2 = (uint8_t)value;
        expected.target_gain = 1279 + ((int32_t)original_drive_gain_table[value] * 31489 >> 15);
        assert(original_chicago_drive_set(&actual, 3, value)); ++checks;
        assert(!memcmp(&actual, &expected, sizeof actual)); ++checks;
    }
    original_chicago_drive state, before;
    original_chicago_drive_init(&state); before = state;
    const unsigned invalid[] = {128, 129, 255, UINT_MAX};
    for (unsigned i = 0; i < sizeof invalid / sizeof *invalid; ++i) {
        assert(!original_chicago_drive_set(&state, 2, invalid[i])); ++checks;
        assert(!original_chicago_drive_set(&state, 3, invalid[i])); ++checks;
        assert(!memcmp(&state, &before, sizeof state)); ++checks;
    }
    assert(!original_chicago_drive_set(0, 2, 64)); ++checks;
    assert(!original_chicago_drive_set(&state, 1, 64)); ++checks;
    assert(!original_chicago_drive_set(&state, 4, 64)); ++checks;
    assert(!memcmp(&state, &before, sizeof state)); ++checks;
    printf("PASS Chicago drive controls: %u checks, all 128 pinned values and full state equality\n", checks);
    return 0;
}
