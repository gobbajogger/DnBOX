"""Compare matched generic voice execution by source line on one identical body."""
from collections import defaultdict
from pathlib import Path
import json,re,subprocess
root=Path(__file__).resolve().parent
stock=root/'stock-pro/smk37/x0x.elf'
lines=root/'stock-pro-bank-lines/smk37/x0x.elf'
def syms(f):
 out={}
 for l in subprocess.check_output(['readelf','-sW',f],text=True).splitlines():
  q=l.split()
  if len(q)==8 and q[0].rstrip(':').isdigit():
   out[q[7]]=int(q[1],16),int(q[2],0)
 return out
def contents(f):
 line=next(l for l in subprocess.check_output(['readelf','-SW',f],text=True).splitlines() if re.search(r'\s\.text\s+PROGBITS\s',l))
 m=re.search(r'\.text\s+PROGBITS\s+(\w+)\s+(\w+)\s+(\w+)',line)
 address,offset,size=map(lambda a:int(a,16),m.groups())
 return address,f.read_bytes()[offset:offset+size]
a,b=syms(stock),syms(lines)
must=['voice_run_generic','_s1_hot_start','_s1_hot_load','_s1_hot_limit']
assert all(a[x]==b[x] for x in must)
start,n=a['voice_run_generic']; end=start+n
x,ld=contents(stock);y,dd=contents(lines)
assert x==y and len(ld)==len(dd)
assert ld[start-x:end-x]==dd[start-x:end-x]
diff=[x+i for i,(u,v) in enumerate(zip(ld,dd)) if u!=v]
assert len(diff)<=4, diff[:10]
rbase=a['_s1_hot_start'][0]; load=a['_s1_hot_load'][0]; limit=a['_s1_hot_limit'][0]
def collect(p,q):
 d=root/f'bank-strict-peer-rebuilt-order-op-pro-{p}-{q}/run.log'
 counts={}
 for row in d.read_text().splitlines():
  if not row.startswith('dnbox-heavy-op,'):continue
  _,c,pc,k,t=row.split(',')
  c,k,t=int(c),int(k),int(t);pc=int(pc,16)
  if c!=0:continue
  pc=pc-rbase+load if rbase<=pc<limit else pc
  if start<=pc<end:
   assert pc not in counts
   counts[pc]=(k,t)
 return counts
p,q=collect(891,317),collect(317,891)
assert [sum(v[0] for v in d.values()) for d in (p,q)]==[842055,907454]
assert [round(sum(v[1] for v in d.values())/2880,3) for d in (p,q)]==[3282.198,3685.849]
pcs=sorted(p.keys()|q.keys())
out=subprocess.check_output(['addr2line','-e',lines],input=''.join(f'{x:x}\n' for x in pcs),text=True).splitlines()
assert len(out)==len(pcs) and sum(x!='??:0' for x in out)>100
groups=defaultdict(lambda:[[0,0],[0,0]])
for pc,line in zip(pcs,out,strict=True):
 for j,source in enumerate((p,q)):
  k,t=source.get(pc,(0,0))
  key=line.rsplit('/firmware/src/',1)[-1]
  groups[key][j][0]+=k;groups[key][j][1]+=t
rows=sorted((dict(line=k,count_891=v[0][0],count_317=v[1][0],
                  ticks_891=v[0][1],ticks_317=v[1][1],delta_us=round((v[1][1]-v[0][1])/2880,3)) for k,v in groups.items()),
            key=lambda r:-abs(r['delta_us']))
assert sum(x['ticks_317']-x['ticks_891'] for x in rows)==sum(v[1] for v in q.values())-sum(v[1] for v in p.values())
print(json.dumps(dict(voice_start=f'{start:08x}',body_bytes=n,text_diff_addresses=[f'{v:08x}' for v in diff],mapped_pc=len(pcs),rows=rows)))
