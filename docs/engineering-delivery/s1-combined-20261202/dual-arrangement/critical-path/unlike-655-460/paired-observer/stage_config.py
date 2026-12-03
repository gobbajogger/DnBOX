#!/usr/bin/env python3
"""Exact RAM snapshots on pinned Pro and Elite Room+noise images."""
ROOTS=(0x01c61e88,0x01c63368)
FIELDS = {
    "in_audio":(0x01c7c0e8,4), "half":(0x01c7c0dc,4),
    "stage":(0x01c3b8f4,4), "framearg":(0x01c3b8f0,4),
    "seq_ext_now":(0x01c3dfe0,4), "xruns":(0x01c3b6f8,4),
    "next":(0x01c3b5f1,1), "core1_mask":(0x01c3b5f4,1),
    "body808":(0x01c3b5f6,1), "guard_count":(0x01c3b87c,4),
    "job":(0x01c3b300,4), "done":(0x01c3b344,4), "mb_bad":(0x01c3b348,4),
}
FIELDS.update({f"step{i}":(0x01c3b9ac+i,1) for i in range(5)})
for lane,base in enumerate(ROOTS):
    for i in range(6):
        for name,o in (("root",940),("stage",941)):
            FIELDS[f"{lane}_{name}_{i}"]=(base+184*i+o,1)
if __name__=="__main__":
    print(",".join(f"{addr:08x}:{size}" for addr,size in FIELDS.values()))
