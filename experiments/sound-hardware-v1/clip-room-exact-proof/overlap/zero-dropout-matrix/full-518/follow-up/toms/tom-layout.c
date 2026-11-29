#include <stddef.h>
#include "drum909.h"
const unsigned tom_fields[] = {
    sizeof(drum909_t), offsetof(drum909_t,tom[0]), sizeof(d9_tom_t),
    offsetof(d9_tom_t,mute), offsetof(d9_tom_t,pitch.left), offsetof(d9_tom_t,env[0].left),
    offsetof(d9_tom_t,env[1].left), offsetof(d9_tom_t,env[2].left), offsetof(d9_tom_t,noise_env.left),
    offsetof(drum909_t,bt[DR_LT]), sizeof(d9_bt_t), offsetof(d9_bt_t,decay), offsetof(d9_bt_t,sweep_time)
};
