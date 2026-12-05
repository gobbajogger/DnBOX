#!/usr/bin/env python3
"""Compare logical route stores in the byte-identical early witness prefix."""
import collections,json,re,sys
from pathlib import Path
w=Path(sys.argv[1])
out={}
for o in ('867-900','900-867'):
 a=w/'placement-profile'/o;b=w/'measure'/('placement-'+o)
 assert (a/'run.fwsc').read_bytes()==(b/'run.fwsc').read_bytes()
 assert (a/'flash.bin').read_bytes()==(b/'flash.bin').read_bytes()
 x=(a/'dma.jsonl').read_bytes().splitlines();y=(b/'dma.jsonl').read_bytes().splitlines()
 assert json.loads(x[-1])['event']=='dma_end'
 h=json.loads(x[0]); end_ms=8450; upper=end_ms*h['hz']//1000
 def crop(z):
    return [l for l in z if (j:=json.loads(l))['event'] in ('dma_witness','dma_epoch') or
        (j['event']=='dma_edge' and j['scheduled_tick']<upper)]
 ax,by=map(crop,(x,y))
 assert ax==by and len(ax)>670
 p,q=[(k/'pcm.raw').read_bytes() for k in (a,b)]
 n=(len(ax)-2)*2048
 assert len(p)>=n and p[:n]==q[:n]
 symbols={r[-1]:int(r[0],16) for l in (a/'symbols').read_text().splitlines() if len(r:=l.split())==3}
 plan=collections.Counter()
 for l in (a/'run.log').read_text().splitlines():
    if not l.startswith('dnbox-stage '):continue
    _,tick,addr,_,value=l.split(' ',4)
    if int(tick)<upper and int(addr,16)==symbols['eng_c1_mask']:
        v=json.loads(value)
        if v[0]: plan[v[1]]+=1
 assert sum(plan.values())>=200
 out[o]={'through_ms_exclusive':end_ms,'matched_dma_edges':len(ax)-2,'matched_pcm_bytes':n,'mask_write_counts':plan}
print(json.dumps(out,indent=2))

