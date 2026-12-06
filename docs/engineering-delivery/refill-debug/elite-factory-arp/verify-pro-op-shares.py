from pathlib import Path
from runpy import run_path
import json
from collections import defaultdict
root=Path(__file__).resolve().parent
read=run_path(str(root/'score-phase.py'))['read']
for lane in (867,900):
 p=root/'op-runs'/f'observed-{lane}'; b=root/'pro-held-stock-runs'/f'observed-{lane}'
 for name in ('run.fwsc','flash.bin','pcm.raw','dma.jsonl','ram','tape.txt'):
    assert (p/name).read_bytes()==(b/name).read_bytes(),(lane,name)
 d,e,t=read(p)
 done=[r for r in t if r[0]=='end' and r[2]==400 and r[3]==204800]
 assert len(done)==1 and all(len(v.split('/')[6].split(';'))==6 for v in done[0][10:12])
 rows=[l.split(',')[1:] for l in (p/'run.log').read_text().splitlines() if l.startswith('dnbox-heavy-op,')]
 assert rows, 'expected opcode/cycle scope at wet callback 400'
 out=[(int(core),int(pc,16),int(visits),int(cost)) for core,pc,visits,cost in rows]
 assert {r[0] for r in out}=={0,1}
 assert all(n>0 and tick>=n for _,_,n,tick in out)
 bins={}
 for core in (0,1):
    by=defaultdict(lambda:[0,0])
    for c,pc,n,ticks in out:
        if c==core:
            pair=by[pc&~255];pair[0]+=n;pair[1]+=ticks
    bins[core]=[(hex(addr),count,ticks,round(ticks/2880,3)) for addr,(count,ticks) in sorted(by.items(),key=lambda it:-it[1][1])[:35]]
 print(json.dumps(dict(lane=lane,callback=400,frame=204800,rows=len(out),top_256byte_pages=bins)))
