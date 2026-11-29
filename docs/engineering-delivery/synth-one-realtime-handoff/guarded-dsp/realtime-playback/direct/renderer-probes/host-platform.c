/* SPDX-License-Identifier: GPL-3.0-only */
#define X0X_IMA_TABLES_DEFINE
#include "ima_adpcm.h"
#include <stdint.h>
/* Serial native algorithm on a host with no second-core backend. */
int plat_cpu2_run(void (*fn)(uint32_t), uint32_t arg) { (void)fn; (void)arg; return 0; }
int plat_cpu2_wait(void) { return 0; }
int plat_cpu2_busy(void) { return 0; }
void plat_cpu2_sync(void) {}
uint32_t plat_ticks24(void) { return 0; }
