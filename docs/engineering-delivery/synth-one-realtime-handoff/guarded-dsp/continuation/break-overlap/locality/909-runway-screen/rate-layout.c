#include "drum909.h"
#include <stddef.h>
const unsigned probe_layout[]={
  sizeof(drum909_t), sizeof(d9_smp_t), offsetof(drum909_t,smp),
  offsetof(d9_smp_t,drive),offsetof(d9_smp_t,pitch),offsetof(d9_smp_t,dist_type),
  offsetof(d9_smp_t,inc),offsetof(d9_smp_t,incf),offsetof(d9_smp_t,frac),
};
