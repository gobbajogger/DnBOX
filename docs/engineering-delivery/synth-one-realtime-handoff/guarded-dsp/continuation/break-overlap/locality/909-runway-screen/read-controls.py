"""Confirm the tests used authored 909 controls, from native—not host—layout."""
import json
from pathlib import Path
import struct
import subprocess
import sys

w=Path(sys.argv[1])
total,size,start,*fields=struct.unpack('<9I',(w/'rate-layout.bin').read_bytes())
sym=next(line.split() for line in subprocess.check_output(
    ['nm','-S',w/'break-1/x0x.elf'],stderr=subprocess.DEVNULL,text=True
).splitlines() if line.endswith(' d909'))
assert total==int(sym[1],16)
off=int(sym[0],16)-0x1c00000+start
result={}
for path in sorted(w.glob('ms-*/shift0/ram.bin')):
    d=path.read_bytes()
    result[path.parts[-3]]=dict(zip(('closed hat','open hat','crash','ride'),[
        dict(zip(('drive','pitch','dist_type','inc','incf','frac'),[
            struct.unpack_from('<'+t,d,off+i*size+a)[0] for t,a in zip('ffIIII',fields)
        ])) for i in range(4)
    ]))
assert result
print(json.dumps(result,indent=2))
