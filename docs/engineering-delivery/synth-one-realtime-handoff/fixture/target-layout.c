#include <stddef.h>
#include "app/original_runtime.h"

#define D(field) offsetof(original_runtime_part, dsp.synthone.e.field)
#define V(field) offsetof(s1c_voice, field)

const unsigned witness_layout[] = {
    sizeof(original_runtime_part),
    offsetof(original_runtime_part, kind),
    offsetof(original_runtime_part, status),
    offsetof(original_runtime_part, arp.cfg.on),
    offsetof(original_runtime_part, dsp.synthone.program),
    D(t), D(v), D(pool_bytes),
    V(gate), V(root), V(stage), sizeof(s1c_voice), S1_CORE_VOICES,
    S1C_P_RVON, S1C_P_RVMIX, S1C_P_DLON, S1C_P_DLMIX
};
