/* SPDX-License-Identifier: GPL-3.0-only
 * Finite native-domain specialization of canonical G-FINAL CHANCE.
 * Finite state law generated with (v*127+50)/100 integer normalization followed by
 * IEEE binary64 q/127, q*6,+.5,truncation in that order. On exactly
 * native integers0..100 transitions are9,25,42,59,76,92. The v75
 * correction preserves double-normalized canonical state4, not5.
 * Exhaustive original-oracle tests retain this finite-domain equivalence.
 */
#include "ui_chance_exact.h"

int ui_chance_prepare_native(int value,uint8_t *prepared)
{
    if (!prepared) return -3;
    *prepared=255;
    if (value<0 || value>100) return -3;
    *prepared=(uint8_t)((value*3+25)/50-(value==75));
    return 0;
}
/* Row-major bits of the three-by-three pip positions in each state. */
uint16_t ui_chance_pip_mask(uint8_t prepared)
{
    static const uint16_t pips[] = {0x000, 0x010, 0x101, 0x111, 0x145, 0x155, 0x16d};
    return pips[prepared];
}
