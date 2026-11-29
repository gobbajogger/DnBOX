#include <stddef.h>
#include "app/original_runtime.h"
const unsigned live_arp_layout[] = {
    sizeof(original_runtime_part),
    offsetof(original_runtime_part, arp.nheld),
    offsetof(original_runtime_part, arp.fired),
    offsetof(original_runtime_part, arp.seq.sequencerLastNotesCount),
    sizeof(((original_runtime_part *)0)->arp.seq.sequencerLastNotesCount),
};
