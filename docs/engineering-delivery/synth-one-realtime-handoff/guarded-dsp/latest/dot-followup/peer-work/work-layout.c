/* Compile with the exact native synth configuration of the observed ELF. */
#include <stddef.h>
#include "app/original_runtime.h"
const unsigned worker_trace_layout[] = {
    sizeof(original_runtime_workspace),
    sizeof(s1c_split),
    offsetof(original_runtime_workspace,s1_worker),
    offsetof(s1c_split,len),
    offsetof(s1c_split,ready),
    offsetof(s1c_split,released),
    S1C_COMMIT_N,
    S1C_SPLIT_SPAN
};
