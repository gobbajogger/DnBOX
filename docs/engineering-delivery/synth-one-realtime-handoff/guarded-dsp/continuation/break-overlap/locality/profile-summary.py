#!/usr/bin/env python3
"""Attribute fallback emulator PC samples and flash-line misses to ELF symbols."""
import argparse
from bisect import bisect_right
from collections import Counter
import json
from pathlib import Path
import struct
import subprocess

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("elf", type=Path)
p.add_argument("ram", type=Path)
p.add_argument("profile", type=Path)
p.add_argument("--top", default=35, type=int)
a = p.parse_args()

symbols = {}
intervals = []
for line in subprocess.check_output(["nm", "-nS", a.elf], text=True).splitlines():
    t = line.split()
    if len(t) not in (3, 4):
        continue
    base = int(t[0], 16)
    symbols[t[-1]] = base
    if len(t) == 4:
        end = base + int(t[1], 16)
        if base < end:
            intervals.append((base, end, t[-1]))
intervals.sort()
bases = [i[0] for i in intervals]
ramstart = symbols["_s1_hot_start"]
flashstart = symbols["_s1_hot_load"]
ramstop = ramstart + symbols["_s1_hot_load_end"] - flashstart
bias, = struct.unpack_from("<i", a.ram.read_bytes(), symbols["s1_hot_delta"] - 0x01C00000)
assert bias == ramstart - flashstart, "SRAM hot island did not load"

def resolve(addr):
    i = bisect_right(bases, addr)
    for start, end, name in reversed(intervals[max(0, i - 4):i]):
        if start <= addr < end:
            return name
    return "<unattributed>"

counts = {k: Counter() for k in ["m0", "m1", "0", "1"]}
fine = {k: Counter() for k in ["m0", "m1"]}
for line in a.profile.read_text().splitlines():
    kind, hex_addr, amount = line.split()
    if kind not in counts:
        continue
    addr = int(hex_addr, 16)
    count = int(amount)
    if ramstart <= addr < ramstop:
        addr -= bias
    name = resolve(addr)
    counts[kind][name] += count
    if kind in fine:
        fine[kind][(name, addr)] += count
print(json.dumps({
    "bins": {k: {"total": sum(v.values()), "top": v.most_common(a.top)}
             for k, v in counts.items()},
    "miss_lines": {k: [[n, hex(x), c] for (n, x), c in v.most_common(a.top)]
                   for k, v in fine.items()},
    "note": "Miss-line address can precede a symbol on overlapping lines; PC counts are time-weighted samples. Directional only, not a qualification run.",
}, indent=2))
