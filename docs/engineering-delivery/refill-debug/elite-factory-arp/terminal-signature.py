#!/usr/bin/env python3
"""Check the exact held notes and ARP end phase independently of the observer."""
from pathlib import Path
from struct import unpack_from
from runpy import run_path
import json

root = Path(__file__).resolve().parent
read = run_path(str(root/'score-phase.py'))['read']
rows = []
for name, slot in (('red-2',1),('unobserved-900',0)):
    run = root/'runs'/name
    data = (run/'ram').read_bytes()
    base = 0x01c61e88 + 0x14e0 * slot - 0x01c00000
    def f(off,fmt):
        return unpack_from('<'+fmt,data,base+off)[0]
    assert f(0xd10,'H') == 899 and f(0xf24,'B') == 6
    keys = [k for k in range(128) if f(0xf28+k,'B')]
    held = [(f(0xf00+2*k,'B'),f(0xf01+2*k,'B')) for k in range(6)]
    assert keys == sorted(k for k,_ in held) == [48,52,55,59,62,65]
    rows.append(dict(order=name,phase=f(0xf18,'Q'),age=f(0xf14,'I'),generated=f(0xef5,'B'),
                     held=held,peak_us=unpack_from('<I',data,0x7c0e0)[0],
                     **read(run)[0]))
assert rows[0]['held'] == rows[1]['held']
assert rows[1]['phase']-rows[0]['phase'] == 256*(rows[1]['age']-rows[0]['age']) == 256*2560
print(json.dumps(rows,indent=2))
