#!/usr/bin/env python3
"""Attribute instruction PCs of pinned voice_run_generic, not total wall time."""
from pathlib import Path
import re,gzip,collections,sys,json
asm=Path(sys.argv[1]); assert asm.is_file()
a={int(m[1],16):m[2].strip() for line in asm.read_text().splitlines() if (m:=re.search(r'^\s*(200[0-9a-f]+):\s*(?:[0-9a-f]{2}\s+)+(.+)',line))}
rng=((0x20070c6,0x200711e,'entry'),
     (0x200711e,0x20071c4,'oscillators'),(0x20071c4,0x20071dc,'fm_phase'),
     (0x20071dc,0x20071f8,'active_slot_test'),(0x20071f8,0x2007250,'envelope_dispatch'),
     (0x2007250,0x2007262,'control_stride'),(0x2007262,0x200733a,'oscillators'),
     (0x200733a,0x2007646,'control_update'),(0x2007646,0x2007690,'oscillators'),
     (0x2007690,0x20077c0,'control_update'),(0x20077c0,0x2007a90,'oscillators'),
     (0x2007a90,0x2007b00,'sub_oscillator'),(0x2007b00,0x2007be6,'fm_phase'),
     (0x2007be6,0x2007c26,'noise'),(0x2007c26,0x2007d48,'filter_and_gain'),
     (0x2007d48,0x2007d68,'accumulate_progress'))
# Region boundaries were assigned in retained ELF assembly. Because compiler
# jump tails can be shared by multiple source stages this is coarse PC
# locality, not inclusive cost, and does not bound each source feature.
assert len(rng)==len({lo for lo,_,_ in rng})
assert all(rng[i][1]==rng[i+1][0] for i in range(len(rng)-1))
for raw,tag in zip(sys.argv[2::2],sys.argv[3::2]):
 file=Path(raw)
 out={i:collections.defaultdict(lambda:[0,0]) for i in [0,1]}
 for s in (gzip.open(file,'rt') if file.suffix=='.gz' else file.open()):
  if not s.startswith('dnbox-op-cost,'):continue
  _,c,p,n,t=s.strip().split(',');c,n,t=map(int,(c,n,t));p=int(p,16)
  p=p+0x003f8180 if p<0x02000000 else p
  if p not in a:continue
  op=a[p]
  family=next(k for l,h,k in rng if l<=p<h)
  if ' / ' in op: div='fm_float_divide' if p==0x2007b70 else ('control_cadence_float_divide' if family=='control_update' else 'shape_edge_float_divide')
  else:div=None
  for k in [family,'total']+([div] if div else []):
   out[c][k][0]+=n;out[c][k][1]+=t
 print(json.dumps({tag:[{k:[n,round(t/2880,4)] for k,(n,t) in x.items()} for x in out.values()]}))
