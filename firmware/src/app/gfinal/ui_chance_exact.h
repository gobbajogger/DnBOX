/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef UI_CHANCE_EXACT_H
#define UI_CHANCE_EXACT_H
#include <stdint.h>
/* Native BChance 0..100 only. Not a generic normalized-double replacement. */
int ui_chance_prepare_native(int value, uint8_t *prepared);
/* Requires a prepared state in 0..6. */
uint16_t ui_chance_pip_mask(uint8_t prepared);
#endif
