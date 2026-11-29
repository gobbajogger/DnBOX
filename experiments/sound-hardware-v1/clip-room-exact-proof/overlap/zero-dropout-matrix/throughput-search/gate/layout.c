#include <stddef.h>
#include "drum808.h"
#include "drum909.h"
#define OFF(T,M) (unsigned)offsetof(T,M)
const unsigned drum_layout[] = {
 sizeof(drum808_t), sizeof(drum909_t),
 OFF(drum808_t,bd.active), OFF(drum808_t,bd.fb),
 OFF(drum808_t,tom[0].active), OFF(drum808_t,tom[0].fb), sizeof(d8_tom_t),
 OFF(drum909_t,tom[0].mute), OFF(drum909_t,tom[0].ph[0]), sizeof(d9_tom_t),
 OFF(drum909_t,smp[0].pos), OFF(drum909_t,smp[0].playing), sizeof(d9_smp_t),
};
