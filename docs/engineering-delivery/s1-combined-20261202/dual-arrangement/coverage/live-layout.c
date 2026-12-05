#include <stddef.h>
#include "app/original_runtime.h"
#define D(field) offsetof(original_runtime_part, dsp.synthone.e.field)
const unsigned layout[] = {sizeof(original_runtime_part),D(c),D(t),D(prepared_voice.mode_flags),D(prepared_voice.osc_kind),D(prepared_voice.osc_frac),D(v),sizeof(s1c_voice),offsetof(s1c_voice,osc_dt),offsetof(s1c_voice,stage)};
