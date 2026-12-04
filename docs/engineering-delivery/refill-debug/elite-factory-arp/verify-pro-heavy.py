from pathlib import Path
from runpy import run_path
from struct import unpack_from
import json
read=run_path('score-phase.py')['read']
for lane in (867,900):
    rows=[]
    for kind in ('stock','native'):
        p=Path(f'pro-held-{kind}-runs')/f'observed-{lane}'
        d,_,t=read(p)
        assert d['dma_scored_halves']==496
        ram=(p/'ram').read_bytes()
        x,guard=[unpack_from('<I',ram,o)[0] for o in (0x7c0ec,0x3b87c)]
        ends=[r for r in t if r[0]=='end']
        last=[v.split('/') for v in ends[-1][10:12]]
        assert [int(q[0]) for q in last]==[lane-1,1767-lane-1]
        assert all(p[6].split(';')==['48','52','55','59','62','65'] for p in last),last
        def wet(x):
            p=x.split('/')
            fmt=lambda v:sum(int(r,16)&0x7fffffff for r in v.split(':'))
            return bool(fmt(p[8]) and fmt(p[9]))
        nwet=sum(1 for r in ends if all(wet(v) and len(v.split('/')[6].split(';'))==6 for v in r[10:12]))
        assert nwet>1
        rows.append(dict(mode=kind,peak_us=max(r[4] for r in ends),xrun=x,guard=guard,misses=d['failed_edges'],scored=d['dma_scored_halves'],verified_wet_6_and_6_callback_ends=nwet))
    print(json.dumps(dict(lane=lane,results=rows)))
