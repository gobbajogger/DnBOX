/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <stdint.h>
static inline int smk_contact_pending(const volatile uint8_t *stable, unsigned count)
{
    for (unsigned k = 0; k < count; ++k)
        if (stable[k] == 1u) return 1;
    return 0;
}
