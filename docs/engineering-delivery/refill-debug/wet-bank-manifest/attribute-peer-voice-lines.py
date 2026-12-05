"""Use a verified line-table-only build for an unchanged replay's generic loop."""
from bisect import bisect_right
from collections import Counter,defaultdict
from pathlib import Path
import json,re,struct,subprocess
root=Path(__file__).resolve().parent
probe=root/'src-elite/build/lane-stock-boundary-pro/smk37'
stock=root/'stock-pro/smk37'
for sec in ('ramtext.bin','c1text.bin','data.bin'):
    assert (stock/sec).read_bytes()==(probe/sec).read_bytes(),sec
text_a,text_b=[(d/'text.bin').read_bytes() for d in (stock,probe)]
assert len(text_a)==len(text_b)
change=[i for i,(a,b) in enumerate(zip(text_a,text_b)) if a!=b]
assert len(change)==4 and change==list(range(change[0],change[0]+4))
old_id,new_id=((struct.unpack_from('<I',t,change[0])[0]) for t in (text_a,text_b))
assert old_id==0x272cc8f6 and new_id==0x33f173d6
def symbols(f):
    out={}
    for raw in subprocess.check_output(['readelf','-Ws',f],text=True).splitlines():
        p=raw.split()
        if len(p)==8 and p[0].endswith(':') and p[0][:-1].isdigit():
            out[p[7]]=(int(p[1],16),int(p[2],0))
    return out
need=('voice_run_generic','_s1_hot_start','_s1_hot_load','_s1_hot_limit')
a,b=(symbols(d/'x0x.elf') for d in (stock,probe))
assert all(a[k]==b[k] for k in need)
low,fnsize=a['voice_run_generic']; high=low+fnsize
runlo,staticlo,runhi=(a[k][0] for k in need[1:])
assert not low<=0x02000120+change[0]<high
ranges=[]
prev=None
for raw in (root/'line-probe-decoded.txt').read_text().splitlines():
    m=re.match(r'^\s*(\S+)\s+(\d+|-)\s+(0x[0-9a-f]+)(?:\s|$)',raw)
    if m is None:continue
    file,num,addr=m.groups();addr=int(addr,16)
    if prev is not None and low<=prev[0]<addr<=high:
        ranges.append((prev[0],addr,prev[1],prev[2]))
    prev=None if num=='-' else (addr,file,int(num))
ranges.sort()
assert all(a[1]<=b[0] for a,b in zip(ranges,ranges[1:])), 'overlapping debug line spans'
pc_lo=[r[0] for r in ranges]
buckets=defaultdict(Counter); lines=defaultdict(Counter); dropped=Counter()
def area(f,l):
    if f != 's1c.c':return f
    for group,start,end in [('oscillator_pair',305,610),('envelope_control',980,1080),
       ('sub_oscillator',1094,1126),('fm_oscillators',1127,1159),('noise_amp',1160,1180),
       ('filter_and_mix',1181,1207),('dispatch',1312,1330)]:
        if start<=l<=end:return group
    return 's1c.c/other'
for row in (root/'bank-peer-op-stock-303-649/run.log').read_text().splitlines():
    if not row.startswith('dnbox-heavy-op,'):continue
    _,c,p,n,t=row.split(',');c,p,n,t=int(c),int(p,16),int(n),int(t)
    x=p-runlo+staticlo if runlo<=p<runhi else p
    if not low<=x<high:continue
    i=bisect_right(pc_lo,x)-1
    if i<0 or x>=ranges[i][1]:
        dropped[c]+=t;continue
    _,_,f,l=ranges[i]
    buckets[c][area(f,l)]+=t
    lines[c][f'{f}:{l}']+=t
expected={r['core']:next(fn['base'][1] for fn in r['selected'] if fn['function']=='voice_run_generic')
          for r in map(json.loads,(root/'bank-peer-op-addresses.jsonl').read_text().splitlines())}
for c in (0,1):
    assert sum(buckets[c].values())+dropped[c]==expected[c] and dropped[c]<expected[c]*0.05
    print(json.dumps(dict(core=c,matched_generic_ticks=expected[c],unmapped=dropped[c],
         buckets=[{'group':k,'ticks':t,'us':round(t/2880,3)} for k,t in buckets[c].most_common()],
         top_lines=[{'source':k,'ticks':t,'us':round(t/2880,3)} for k,t in lines[c].most_common(14)])))
