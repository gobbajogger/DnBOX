#!/usr/bin/env python3
"""Classify base opcode cost, never elapsed or hardware. Only use parity-checked captures."""
import collections,re,struct,subprocess,sys
from pathlib import Path
nm,obj,elf,run=sys.argv[1:]; run=Path(run)
sy={}
for row in subprocess.check_output([nm,'-nS',elf],text=True).splitlines():
 p=row.split()
 if len(p) in (3,4): sy[p[-1]]=int(p[0],16),int(p[1],16) if len(p)==4 else 0
lo,n=sy['voice_run_generic']; end=lo+n
ram=(run/'ram.bin').read_bytes()
delta,=struct.unpack_from('<I',ram,sy['s1_hot_delta'][0]-0x1c00000)
hot=(lo+delta)&0xffffffff
op={}
for line in subprocess.check_output([obj,'-d','--mcpu=r3',f'--start-address={lo:#x}',f'--stop-address={end:#x}',elf],text=True).splitlines():
 m=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)(.*)$',line)
 if not m: continue
 pc=int(m[1],16); s=m[3].split('#')[0].strip()
 if not lo<=pc<end:continue
 op[pc]=('stack' if re.search(r'\[(?:--)?sp(?=[+\]\s])',s) else
         'other memory' if '[' in s else 'fp' if '(f)' in s else
         'control' if re.search(r'\b(?:if|iff|goto|call|rets|rts)\b',s) else 'other')
counts=[collections.Counter(),collections.Counter()]
for l in (run/'run.log').open():
 if not l.startswith('dnbox-op-cost,'):continue
 _,c,p,n,t=l.strip().split(',');p=int(p,16);c=int(c)
 if hot<=p<hot+(end-lo): p=p-hot+lo
 if lo<=p<end:counts[c][op[p]]+=int(t)
for i,h in enumerate(counts):
 assert h['fp']>0
 print(i,{k:round(v/2880,3) for k,v in h.items()},'total',round(sum(h.values())/2880,3))
