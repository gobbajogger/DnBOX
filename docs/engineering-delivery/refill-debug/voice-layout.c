#include <stddef.h>
#include "s1c.h"
const unsigned voice_probe_layout[] = {
 sizeof(s1c), sizeof(s1c_voice), offsetof(s1c,prepared_voice.osc_frac[0]),
 offsetof(s1c,prepared_voice.osc_kind[0]), offsetof(s1c,prepared_voice.mode_flags),
 offsetof(s1c,v[0]), offsetof(s1c_voice,root), offsetof(s1c_voice,stage)
};
