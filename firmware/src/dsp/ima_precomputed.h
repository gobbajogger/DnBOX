/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <stdint.h>
#include "../../hal/fm_mac.h"

/* Shared with the 909. Initialize before publishing a BREAK bank; both
 * engine initialization and standalone breaks_init establish that order. */
extern uint16_t d9_ima_delta[89][8];
extern uint8_t d9_ima_index[89][8];
void d9_init_ima_transitions(void);

static inline __attribute__((always_inline)) int32_t ima_precomputed_decode(const uint8_t *data, uint32_t i,
                                              int32_t *pred, int32_t *index)
{
    const uint32_t byte = data[i >> 1];
    const unsigned code = (i & 1u) ? (byte >> 4) : (byte & 15u);
    const unsigned magnitude = code & 7u;
    const int32_t delta = d9_ima_delta[*index][magnitude];
    const int32_t next = d9_ima_index[*index][magnitude];
    *pred = fm_sat16(*pred + ((code & 8u) ? -delta : delta));
    *index = next;
    return *pred;
}
