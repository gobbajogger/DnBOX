#!/usr/bin/env python3
"""Read compact Synth One Room gating inputs from a native Pro RAM snapshot."""
import argparse
import json
from pathlib import Path
import struct
import subprocess

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("nm")
p.add_argument("elf")
p.add_argument("layout", type=Path)
p.add_argument("ram", type=Path)
a = p.parse_args()
part,kind,_,_,prog,params,*_ = struct.unpack("<17I",a.layout.read_bytes())
row = next(l.split() for l in subprocess.check_output([a.nm,"-S",a.elf],text=True).splitlines() if l.split()[-1:] == ["original_bass"])
assert int(row[1],16) == 2*part, row
start = int(row[0],16)-0x01c00000
b = a.ram.read_bytes()
assert start>=0 and start+2*part<=len(b)
ids = [0,1,2,5,6,7,10,11,12,14,16,17,18,19,21,22,23,24,25,26,27,28,29,30,145,32,34,35,36,37,38,39,40,41,42,43,44,46,116,117,118,119,121,143,144,149]
room = {32,37,39,40,119,132,133,134}
bits = lambda x: struct.pack("<f",x)
f32 = lambda x: struct.unpack("<f",bits(x))[0]
for lane in range(2):
    o = start + lane*part
    assert b[o+kind] == 2
    c = struct.unpack_from("<46f",b,o+params-184)
    t = struct.unpack_from("<150f",b,o+params)
    sr,c2 = struct.unpack_from("<2f",b,o+params+600)
    assert sr == 44100.0 and 0.99 < c2 < 1.0
    c1 = f32(1-c2)
    moving = [j for j,x in zip(ids,c,strict=True) if bits(f32(c1*t[j])+f32(c2*x)) != bits(x)]
    rmove = sorted(room.intersection(moving))
    print(json.dumps(dict(lane=lane,program=1+struct.unpack_from("<H",b,o+prog)[0],sr=sr,c2=c2,
                          room_lfo=t[51],moving=moving,room_moving=rmove,
                          old_fixed_gate=not moving and t[51]==0,new_fixed_gate=not rmove and t[51]==0)))
