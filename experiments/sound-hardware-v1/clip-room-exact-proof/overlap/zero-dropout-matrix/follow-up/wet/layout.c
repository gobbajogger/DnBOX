#include <stddef.h>
#include "app/original_runtime.h"
#define OFF(t, f) (unsigned)__builtin_offsetof(t, f)
const unsigned layout[] = {
    sizeof(original_runtime_part),
    OFF(original_runtime_part, kind), OFF(original_runtime_part, status),
    OFF(original_runtime_part, dsp.synthone.program),
    OFF(original_runtime_part, dsp.synthone.e.t),
    OFF(original_runtime_part, dsp.synthone.e.ddec),
    OFF(original_runtime_part, dsp.synthone.e.d1),
    OFF(original_runtime_part, dsp.synthone.e.r1),
    OFF(original_runtime_part, dsp.synthone.e.rv.lp),
    OFF(original_runtime_part, dsp.synthone.e.v[0].root), sizeof(s1c_voice),
};
