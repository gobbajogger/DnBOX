from bisect import bisect_right
from collections import defaultdict
from pathlib import Path
from struct import unpack_from
import json
here=Path(__file__).resolve().parent
symbols={}
text=[]
for line in (here/'pro-symbols.txt').read_text().splitlines():
  p=line.split()
  if len(p)==4:
    x,size,t,n=p
    symbols[n]=int(x,16)
    if t in ('T','t') and int(size,16):
      text.append((int(x,16),int(x,16)+int(size,16),n))
  elif len(p)==3: symbols[p[-1]]=int(p[0],16)
text.sort()
starts=[x[0] for x in text]
rl,ll,rh=[symbols[x] for x in ('_s1_hot_start','_s1_hot_load','_s1_hot_limit')]
assert rl==0x1c08000 and ll==0x2000180 and rh==0x1c144d8
for lane in (867,900):
  p=here/'op-runs'/f'observed-{lane}'
  ram=(p/'ram').read_bytes()
  actual=unpack_from('<I',ram,symbols['s1_hot_delta']-0x01c00000)[0]
  assert actual==(rl-ll)&0xffffffff
  rows=[]
  for l in (p/'run.log').read_text().splitlines():
    if not l.startswith('dnbox-heavy-op,'):continue
    _,core,pc,n,t=l.split(',')
    pc=int(pc,16); orig=pc-rl+ll if rl<=pc<rh else pc
    idx=bisect_right(starts,orig)-1
    name=text[idx][2] if idx>=0 and orig<text[idx][1] else 'unresolved'
    rows.append((int(core),pc,orig,int(n),int(t),name))
  assert len(rows)=={867:17732,900:17726}[lane]
  for core in (0,1):
    t=defaultdict(lambda:[0,0])
    for c,pc,orig,count,ticks,name in rows:
      if c!=core:continue
      item=t[name];item[0]+=count; item[1]+=ticks
    print(json.dumps(dict(lane=lane,core=core,ticks=sum(q[1] for q in t.values()),top=[(n,k,round(s/2880,6)) for n,(k,s) in sorted(t.items(),key=lambda kv:-kv[1][1])[:24]])))
