#include <stddef.h>
#include "app/original_runtime.h"
#include "seq/sequencer.h"
#define D(field) offsetof(original_runtime_part, dsp.synthone.e.field)
const unsigned idle_layout[] = {
    sizeof(original_runtime_part),
    offsetof(original_runtime_part, kind),
    offsetof(original_runtime_part, status),
    offsetof(original_runtime_part, keys),
    sizeof(((original_runtime_part *)0)->keys),
    offsetof(original_runtime_part, arp.cfg.on),
    offsetof(original_runtime_part, arp.nheld),
    offsetof(original_runtime_part, dsp.synthone.program),
    D(t), D(v), sizeof(s1c_voice), S1_CORE_VOICES,
    offsetof(s1c_voice, gate), offsetof(s1c_voice, stage), offsetof(s1c_voice, sustained),
    D(nheld), D(nlast), D(pool_bytes), offsetof(seq_t, playing), sizeof(seq_t),
    S1C_P_PHMIX, S1C_P_PANA, S1C_P_DLON, S1C_P_DLMIX, S1C_P_RVON, S1C_P_RVMIX,
};
