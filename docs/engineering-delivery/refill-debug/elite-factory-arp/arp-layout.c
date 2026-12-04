#include <stddef.h>
#include "app/original_runtime.h"
#define O(T,F) offsetof(T,F)
const unsigned layout[]={
sizeof(original_runtime_part),O(original_runtime_part,keys[ORIGINAL_INPUT_USB]),
O(original_runtime_part,arp.nheld),O(original_runtime_part,arp.held),
O(original_runtime_part,arp.age),O(original_runtime_part,arp.clk_pos),O(original_runtime_part,arp.clk_beat),
O(original_runtime_part,arp.seq.gateOpen),O(original_runtime_part,arp.seq.sequencerLastNotesCount),
O(original_runtime_part,arp.seq.sequencerLastNotes),O(original_runtime_part,arp.seq.mStepCounter),
O(original_runtime_part,arp.seq.lastPosition),O(original_runtime_part,arp.seq.mBeatTime),
O(original_runtime_part,dsp.synthone.program),sizeof(s1c_voice),O(original_runtime_part,dsp.synthone.e.v),O(s1c_voice,gate),O(s1c_voice,root),O(s1c_voice,stage),O(original_runtime_part,dsp.synthone.e.t),O(original_runtime_part,dsp.synthone.e.r1),O(original_runtime_part,dsp.synthone.e.d1)
};
