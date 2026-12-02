/* SPDX-License-Identifier: GPL-3.0-only */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "drum808.c"

void render_bank(d8_bank_t *b, float *bus, float *pair, int n, int cb)
{
    bank_block(b, bus, pair, n, cb);
}
#ifdef TEST_CANDIDATE
unsigned probe_quiet(d8_bank_t *b, float *bus, float *pair, int cb, unsigned max)
{
    return bank_quiet_tile(b, bus, pair, cb, max);
}
#endif
