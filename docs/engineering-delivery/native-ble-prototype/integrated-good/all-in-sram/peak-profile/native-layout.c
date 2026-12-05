#include <stddef.h>
#include "s1c_config.h"
#include "s1c.h"
const unsigned layout_proof[] __attribute__((section(".layout_proof"))) = {
  sizeof(s1c), offsetof(s1c,v),sizeof(s1c_voice), offsetof(s1c_voice,ea),offsetof(s1c_voice,ef),
  offsetof(s1c_voice,root),offsetof(s1c_voice,kc),offsetof(s1c_voice,amp_drive),
  offsetof(s1c_voice,filter_drive),offsetof(s1c_voice,fold_stage),offsetof(s1c_voice,gate),
  offsetof(s1c_env,y),offsetof(s1c_env,a),offsetof(s1c_env,prev),offsetof(s1c_env,mode),sizeof(s1c_env)
};
