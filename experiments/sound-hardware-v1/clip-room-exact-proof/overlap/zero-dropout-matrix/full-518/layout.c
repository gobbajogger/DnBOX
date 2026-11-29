#include "app/original_runtime.h"
#include "dsp/breaks.h"
#define OFF(t,f) __builtin_offsetof(t,f)
const unsigned mix_layout[] = {
 sizeof(original_runtime_part), OFF(original_runtime_part,kind), OFF(original_runtime_part,status),
 OFF(original_runtime_part,dsp.synthone.program), OFF(original_runtime_part,dsp.synthone.e.t),
 OFF(original_runtime_part,dsp.synthone.e.d1), OFF(original_runtime_part,dsp.synthone.e.r1),
 OFF(original_runtime_part,dsp.synthone.e.v[0].root), sizeof(s1c_voice),
 OFF(original_runtime_part,keys[ORIGINAL_INPUT_SEQUENCE]), OFF(original_runtime_part,dsp.chicago.voice.control_updates),
 OFF(original_runtime_part,dsp.chicago.voice.counter), OFF(original_runtime_part,dsp.chicago.voice.raw_note),
 sizeof(breaks_t), OFF(breaks_t,running), OFF(breaks_t,trigger_count), OFF(breaks_t,st_trigs),
 OFF(breaks_t,cur), OFF(breaks_t,v), sizeof(brk_voice_t), OFF(brk_voice_t,on), OFF(brk_voice_t,pos),
 OFF(brk_voice_t,idx), OFF(brk_voice_t,s0), OFF(brk_voice_t,snap),sizeof(brk_bank_t),OFF(brk_bank_t,n)
};
