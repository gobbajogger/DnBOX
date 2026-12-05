#include <stddef.h>
#include "app/original_runtime.h"
#define O(t,f) __builtin_offsetof(t,f)
const unsigned offsets[]={
 sizeof(original_runtime_part), sizeof(s1c_voice),
 O(original_runtime_part,dsp.synthone.e),O(original_runtime_part,dsp.synthone.program),
 O(s1c,v),O(s1c,prepared_voice.osc_kind),O(s1c,prepared_voice.osc_frac), O(s1c,prepared_voice.mode_flags),
 O(s1c_voice,ph),O(s1c_voice,osc_step),O(s1c_voice,kc),O(s1c_voice,stage),O(s1c_voice,root)
};
