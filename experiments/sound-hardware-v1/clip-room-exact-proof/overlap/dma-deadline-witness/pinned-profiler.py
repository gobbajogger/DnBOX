#!/usr/bin/env python3
"""Use a PCM-preserving trace to time full repeated banks on the existing strict pin."""
import bisect
import collections
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

base, traced, elf = map(Path, sys.argv[1:4])
raw = (traced / 'work/audio.raw').read_bytes()
assert raw == (base / 'work/audio.raw').read_bytes()
events = [(int(t), int(c)) for t, c in re.findall(
    rb'half (\d+) ms (\d+)\n', (traced / 'run.log').read_bytes())]
words = [w[0] for w in struct.iter_unpack('<I', raw)]
prefix = len(words) - 512 * len(events)
assert 0 < prefix < len(words)
assert all(a[1] < b[1] for a, b in zip(events, events[1:]))
assert prefix % 512 == 351  # known fixture output alignment, not a general rule
stale = []
for i in range(2, len(events)):
    start = prefix + 512 * i
    block = words[start:start+512]
    if any(block) and block == words[start-1024:start-512]:
        stale.append({'first_frame': start, 'inferred_activation_ms': events[i-1][0],
                      'retirement_ms': events[i][0], 'inferred_activation_tick': events[i-1][1]})
syms = sorted((int(p[0], 16), int(p[1], 16), p[3])
              for l in subprocess.run(['nm', '-nS', str(elf)], capture_output=True, text=True,
                                      check=True).stdout.splitlines()
              if len(p := l.split()) == 4 and p[2] in 'Tt' and int(p[1], 16))
addresses = [s[0] for s in syms]
profile = collections.defaultdict(collections.Counter)
for line in (traced / 'pc.txt').read_text().splitlines():
    core, pc, n = line.split()
    if core not in {'0', '1'}:
        continue
    addr = int(pc, 16)
    i = bisect.bisect_right(addresses, addr) - 1
    name = syms[i][2] if i >= 0 and addr < syms[i][0] + syms[i][1] else '(unmapped)'
    profile[core][name] += int(n)
print(json.dumps({'raw_sha256': hashlib.sha256(raw).hexdigest(),
                  'stale': stale, 'stale_before_first_usb_note': sum(s['inferred_activation_ms'] < 4400 for s in stale),
                  'profile_range_ms': [4520, 4560], 'counts': {k: v.most_common(20) for k, v in sorted(profile.items())}},
                 indent=2))
