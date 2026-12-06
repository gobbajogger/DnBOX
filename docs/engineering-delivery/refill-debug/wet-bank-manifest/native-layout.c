#include <stddef.h>
#include "app/original_runtime.h"
#define O(T,F) offsetof(T,F)
const unsigned layout[] __attribute__((section(".bank_layout"),used))={
 sizeof(original_runtime_part), O(original_runtime_part,kind), O(original_runtime_part,status),
 O(original_runtime_part,arp.cfg.on), O(original_runtime_part,dsp.synthone.program),
 O(original_runtime_part,dsp.synthone.e.t), O(original_runtime_part,dsp.synthone.e.v),
 O(s1c_voice,gate), O(s1c_voice,root), O(s1c_voice,stage), sizeof(s1c_voice),
 S1C_P_RVON,S1C_P_RVMIX,S1C_P_DLON,S1C_P_DLMIX
};
