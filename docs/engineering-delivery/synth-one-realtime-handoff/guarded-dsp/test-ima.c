/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <stdio.h>
#include "drum909.c"

int main(void)
{
    d9_init_ima_transitions();
    unsigned long long cases = 0;
    for (int index = 0; index <= 88; ++index) {
        for (int code = 0; code < 16; ++code) {
            uint8_t data = (uint8_t)(code | (code << 4));
            const int step = IMA_STEP_T[index];
            const int delta = step / 8 + ((code & 4) ? step : 0)
                                      + ((code & 2) ? step / 2 : 0)
                                      + ((code & 1) ? step / 4 : 0);
            for (int predictor = -32768; predictor <= 32767; ++predictor) {
                int32_t p = predictor, i = index;
                int expected = predictor + ((code & 8) ? -delta : delta);
                expected = expected < -32768 ? -32768 : expected > 32767 ? 32767 : expected;
                int ix = index + IMA_IDX_T[code & 7];
                ix = ix < 0 ? 0 : ix > 88 ? 88 : ix;
                assert(d9_ima_decode(&data, cases % 2u, &p, &i) == expected && i == ix && p == expected);
                ++cases;
            }
        }
    }
    printf("%llu predictor/index/nibble combinations exact, table %zu bytes\n", cases, sizeof d9_ima_transition);
}
