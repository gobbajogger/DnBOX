#!/usr/bin/env python3
"""Read route dispatch snapshots only if the passive replay preserves raw witness bytes."""
from collections import Counter
import hashlib,json,re,sys
from pathlib import Path
d=Path(sys.argv[1])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
out={}
for order in ('867-900','900-867'):
    for arm in ('control','candidate'):
        k=f'{arm}-{order}'
        p=d/'route-held'/k
        base=d/'held'/k
        assert p.is_dir()
        for f in ('dma.jsonl','pcm.raw','ram','flash.bin','run.fwsc'):
            assert sha(p/f)==sha(base/f),f'route observer changed {k}/{f}'
        symbols={a[-1]:int(a[0],16) for l in (p/'symbols').read_text().splitlines() if len(a:=l.split())==3}
        mark=symbols['eng_c1_mask']
        dbg=symbols['x0x_dbg']+16
        snapshots=[]
        r=Counter()
        r_plans=Counter()
        callbacks=0
        for line in (p/'run.log').open():
            if not line.startswith('dnbox-stage '):
                continue
            m=re.fullmatch(r'dnbox-stage (\d+) ([0-9a-f]+) (\d+) (\[.*\])\n',line)
            assert m,line
            t,address,e,v=m.groups(); addr=int(address,16); v=json.loads(v)
            if addr==dbg and v[0]==1:
                callbacks+=1
            if addr==mark and v[0]:
                r[v[1]]+=1
                r_plans[v[3]]+=1
                snapshots.append({'tick':int(t),'plan':v[3],'mask':v[1],'work':v[7:12],'mix':v[12:]})
        assert callbacks>=150 and sum(r.values())>=200,(k,callbacks,r)
        out[k]={'callback_starts':callbacks,'mask_writes':dict(r),'selected_plan_reads':dict(r_plans),
                'raw_route_snapshots':snapshots,'receipt':{f:sha(p/f) for f in ('dma.jsonl','pcm.raw','ram','flash.bin','run.fwsc')}}
print(json.dumps(out,indent=2))

