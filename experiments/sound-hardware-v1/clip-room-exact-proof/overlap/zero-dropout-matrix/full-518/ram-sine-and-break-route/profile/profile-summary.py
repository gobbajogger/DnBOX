#!/usr/bin/env python3
"""Summarize pinned runner PC weights and XIP miss counts. They are not equivalent units."""
import bisect,collections,hashlib,json,re,subprocess,sys
from pathlib import Path
elf, trace, prof = map(Path,sys.argv[1:])
syms=[]
for row in subprocess.check_output(['nm','-nS',str(elf)],text=True,stderr=subprocess.DEVNULL).splitlines():
    t=row.split()
    if len(t)==4 and t[2].lower()=='t' and int(t[1],16)>0:
        a,n=int(t[0],16),int(t[1],16); syms.append((a,a+n,t[3]))
syms.sort()
beg=[a for a,_,_ in syms]
agg={k:collections.Counter() for k in ('0','1','m0','m1')}
counts=collections.Counter()
for kind,p,v in (row.split() for row in (prof/'pc.txt').read_text().splitlines() if row.strip()):
    assert kind in agg and int(v)>0
    p=int(p,16); n=int(v); i=bisect.bisect_right(beg,p)-1
    if kind.startswith('m'):
        assert not (p%64)
        left=max(0,i)
        while left>0 and syms[left-1][1]>p: left-=1
        right=bisect.bisect_left(beg,p+64)
        candidates=[name for a,b,name in syms[left:right] if a<p+64 and b>p]
        name=' + '.join(candidates) if candidates else 'unattributed'
    else:
        name=syms[i][2] if i>=0 and p<syms[i][1] else 'unattributed'
    agg[kind][name]+=n
    counts[kind]+=1
def edges(d):
    return list(map(int,re.findall(r'^half \d+ ms (\d+)$',(d/'run.log').read_text(),re.M)))
et,ep=edges(trace),edges(prof)
assert len(et)==len(ep)==616 and all(a<b for a,b in zip(ep,ep[1:]))
same={n:(trace/n).read_bytes()==(prof/n).read_bytes() for n in ('bench.fwsc','flash.bin','work/audio.raw','ram.bin')}
data=dict(time_slice_ms=[6200,6240], weights={k:sum(a.values()) for k,a in agg.items()},
          unique_records=dict(counts), top={k:a.most_common(20) for k,a in agg.items()},
          same=same,total_edges=len(et),different_edge_cycles=sum(a!=b for a,b in zip(et,ep)),
          pc_file_sha256=hashlib.sha256((prof/'pc.txt').read_bytes()).hexdigest())
print(json.dumps(data,indent=2))
