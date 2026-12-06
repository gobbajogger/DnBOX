#!/usr/bin/env python3
"""Falsify dormant Room on the exact packed Pro dual #827 peak."""
from hashlib import file_digest
from pathlib import Path
import json
import sys

log = Path(sys.argv[1])
with log.open('rb') as f:
    assert file_digest(f, 'sha256').hexdigest() == '3d5267cd20360e7c7c119518d8c9af0b45da77a69b6480ec515bb2f25527c495'
pcs = {
    0x200be48: 'decimated_updates',
    0x200be5c: 'taps',
    0x200bea2: 'uncommitted_reads',
    0x200bec2: 'exp_sentinel_tests',
    0x200beca: 'executed_committed_mantissa_reads',
    0x200bf80: 'stage_writes',
}
out = [dict.fromkeys(pcs.values(), 0) for _ in range(2)]
ranges = [[0, 0] for _ in range(2)]
for l in log.open():
    if not l.startswith('dnbox-op-cost,'):
        continue
    _, c, pc, n, q = l.strip().split(',')
    c, pc, n, q = int(c), int(pc, 16), int(n), int(q)
    if 0x1c08000 <= pc < 0x1c14780:
        pc += 0x2000180 - 0x1c08000
    if pc in pcs:
        out[c][pcs[pc]] += n
    if 0x200be48 <= pc < 0x200bf08:
        ranges[c][0] += q
    if 0x200bf08 <= pc < 0x200c192:
        ranges[c][1] += q
for c in range(2):
    assert [out[c][k] for k in pcs.values()] == [256, 1024, 0, 1024, 1024, 1024], out
    out[c]['reads_lowpass_us'] = round(ranges[c][0] / 2880, 3)
    out[c]['commit_us'] = round(ranges[c][1] / 2880, 3)
print(json.dumps(out, indent=2))
