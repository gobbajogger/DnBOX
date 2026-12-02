from pathlib import Path
import bisect
from collections import Counter
import hashlib
import json
import os
import struct
import subprocess
import sys

root=Path(sys.argv[1]); elf=Path(sys.argv[2])
a,b=(root / n for n in ('witness-0-8500','pc-count-0-8500'))
shas={}
for n in ('dac.s16le','dma.jsonl','ram.bin','flash.bin'):
    dat=(b/n).read_bytes()
    assert dat==(a/n).read_bytes(), n
    shas[n]=hashlib.sha256(dat).hexdigest()
ram=(b/'ram.bin').read_bytes()
table={}; funcs=[]
for line in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',elf],text=True).splitlines():
    x=line.split()
    if len(x) not in (3,4):continue
    addr=int(x[0],16); table[x[-1]]=addr
    if len(x)==4 and x[-2] in 'tTwW':
        n=int(x[1],16)
        if n: funcs.append((addr,addr+n,x[-1]))
funcs.sort()
starts=[x[0] for x in funcs]
load,end,hot=(table[x] for x in ('_s1_hot_load','_s1_hot_load_end','_s1_hot_start'))
read=lambda k: struct.unpack_from('<I',ram,table[k]-0x1c00000)[0]
assert (load+read('s1_hot_delta')) & 0xffffffff == hot
assert not read('fm1_delay_code_delta')
counts=[Counter(),Counter()]
window=None
for ln in (b/'run.log').open():
    if ln.startswith('dnbox-pc-count-window,'):
        assert window is None
        window=list(map(int,ln.split(',')[1:]))
    elif ln.startswith('dnbox-pc-count,'):
        _,core,raw,n=ln.strip().split(',')
        pc=int(raw,16); n=int(n)
        if hot<=pc<hot+end-load:pc=load+pc-hot
        i=bisect.bisect_right(starts,pc)-1
        s,e,name=funcs[i]
        counts[int(core)][name if s<=pc<e else '<unmapped>']+=n
assert window and all(d['voice_run_generic'] for d in counts)
print(json.dumps(dict(window=window,full_raw_equality=shas,counts=counts),indent=2))
