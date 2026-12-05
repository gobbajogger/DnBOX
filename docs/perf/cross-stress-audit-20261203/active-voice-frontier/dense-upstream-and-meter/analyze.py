import lzma, os
from collections import defaultdict
from pathlib import Path
import json
d=Path(os.environ.get("DENSE_TRACE_ROOT",Path(__file__).parent))
def traces(m):
 s=json.loads((d/m/'score.json').read_text())
 arm=s['arm']-33423360
 table=defaultdict(list)
 path=d/m/"run/steps.log"
 text=path.read_text() if path.exists() else lzma.open(path.with_suffix(".log.xz"),"rt").read()
 for ln in text.splitlines():
  if not ln.startswith('dnbox-dense,'):continue
  _,t,c,sp,k,pc,v,h,d8,seq,st,arg,mask,n,fx,g=ln.split(',')
  t,c,sp,pc,v,h,d8,seq,st,arg,mask,n,fx,g=map(int,(t,c,sp,pc,v,h,d8,seq,st,arg,mask,n,fx,g))
  # firmware increments halves at callback end just before recording last_us and max_us
  if k=='w' and pc in (0x1c7c0e0,0x1c7c0f8): h-=1
  table[h].append((t,c,sp,k,pc,v,d8,seq,st,arg,mask,n,fx,g))
 out={}
 for h,rows in table.items():
  def pick(k,pc,v=None):return [x for x in rows if x[3]==k and x[4]==pc and (v is None or x[5]==v)]
  irq=pick('p',0)
  if len(irq)!=1 or len(pick('w',0x1c7c0f8))!=1: continue
  open_=irq[0][0]
  ts=lambda arr:[round((x[0]-open_)/2880,3) for x in arr]
  st0=pick('w',0x1c3b8f4,0)
  tick,pause=divmod(open_-arm,33423360)
  if not st0: continue
  result=dict(h=h,opens_after_edge=tick,phase_us=round(pause/2880,3),max_us=pick('w',0x1c7c0f8)[0][5],
     stages=[(x[6],x[7],x[9]&255 or 256) for x in st0],
     stage0=ts(st0),stage1=ts(pick('w',0x1c3b8f4,1)),stage2=ts(pick('w',0x1c3b8f4,2)),
     stage3=ts(pick('w',0x1c3b8f4,3)),stage4=ts(pick('w',0x1c3b8f4,4)),
     fx_calls=ts(pick('p',7)),last_fx_store=ts(pick('w',0x1c3b8dc))[-1:],
     output=ts(pick('p',8)), masks=[x[10] for x in st0],guard=st0[0][-1])
  key=st0[0][6]
  assert key not in out,(m,key)
  out[key]=result
 assert max(a['max_us'] for a in out.values())==s['peak_us']
 return out
b,c=map(traces,('tag33','linear'))
o={}
for k in (max(b,key=lambda k:b[k]['max_us']),max(c,key=lambda k:c[k]['max_us'])):
 o[k]=dict(baseline=b.get(k),linear=c.get(k))
match=b.keys()&c.keys()
pairs=[(x,c[x]['max_us']-b[x]['max_us']) for x in match if b[x]['stages']==c[x]['stages']]
print(json.dumps(dict(cases=o,matched_geometry=len(pairs),common_keys=len(match),tag33_rows=len(b),linear_rows=len(c),
                    largest_delta_us=max(pairs,key=lambda x:x[1]),smallest_delta_us=min(pairs,key=lambda x:x[1])),indent=2))
