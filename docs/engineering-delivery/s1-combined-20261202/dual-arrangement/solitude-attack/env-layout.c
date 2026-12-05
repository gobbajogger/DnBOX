#include <stddef.h>
#include <stdint.h>
#include "dsp/s1c/s1c_config.h"
#include "dsp/s1c/s1c.h"
const uint32_t offsets[] = { offsetof(s1c_voice,ea),offsetof(s1c_voice,ef),offsetof(s1c_voice,gate),offsetof(s1c_voice,root),offsetof(s1c_voice,stage),offsetof(s1c_voice,fold_stage),sizeof(s1c_voice),offsetof(s1c_env,mode),offsetof(s1c_env,y),offsetof(s1c_env,a),offsetof(s1c_env,prev) };
