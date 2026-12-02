#!/usr/bin/env python3
"""Validate the pinned frame-control profile against its uninstrumented witness."""
import json
import hashlib
import sys
from collections import Counter
from pathlib import Path
root = Path(sys.argv[1])
plain = root / 'witness-0-8500'
observed = root / 'framecontrol-linked-0-8500'
hashes = {}
for n in ('dac.s16le','dma.jsonl','ram.bin','flash.bin'):
    data = (observed / n).read_bytes()
    assert data == (plain / n).read_bytes(), n
    hashes[n] = hashlib.sha256(data).hexdigest()
calls = {'0':Counter(), '1':Counter()}
for line in (observed/'run.log').open():
    if line.startswith('dnbox-frame-cost,'):
        _,t,core,pc,runtime,delta = line.strip().split(',')
        assert int(delta) == 0 and 14651018514 <= int(t) < 14688375000
        assert (int(pc,16) - int(runtime,16)) in (0,0x3f8180)
        calls[core][pc] += 1
common=['02007178','020072ba','020072e6','02007310','02007394','020073a6']
for counts in calls.values():
    assert counts['020070c6'] == counts['02007a58'] == 3072
    assert counts['0200cd42'] == counts['0200cd46'] == 3
    assert all(counts[x] == 384 for x in common)
print(json.dumps({'observed_matches_baseline': hashes, 'counts_by_core': calls,
                  'shared_control_calls': common}, indent=2))
