/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef DNBOX_FM_MAC_H
#define DNBOX_FM_MAC_H

#ifdef __PI32V2__
#include <stdint.h>
extern uintptr_t s1_hot_delta;
#define FM1_RENDER_ENTRY(fn) ((__typeof__(&(fn)))((uintptr_t)(fn) + s1_hot_delta))
#else
#define FM1_RENDER_ENTRY(fn) (fn)
#endif

/* The strict PI32 model gives these instructions two roundings, as in a
 * separate float multiply and add or subtract. Keep the machine instruction
 * opt-in until the same behavior is verified on both physical models. */
static inline __attribute__((always_inline)) float fm_mac_add(float acc, float x, float y)
{
#if defined(DNBOX_DIAG_FMAC) && DNBOX_DIAG_FMAC && defined(__PI32V2__)
    __asm__("%0 += %1 * %2 (f)" : "+r"(acc) : "r"(x), "r"(y));
    return acc;
#else
    return acc + x * y;
#endif
}

static inline __attribute__((always_inline)) float fm_mac_sub(float acc, float x, float y)
{
#if defined(DNBOX_DIAG_FMAC) && DNBOX_DIAG_FMAC && defined(__PI32V2__)
    __asm__("%0 -= %1 * %2 (f)" : "+r"(acc) : "r"(x), "r"(y));
    return acc;
#else
    return acc - x * y;
#endif
}

#endif
