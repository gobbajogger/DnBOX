from pathlib import Path
from runpy import run_path
import json
root=Path(__file__).resolve().parent
read=run_path(str(root/'score-phase.py'))['read']
for lane,want in ((2,6),(900,11)):
    ref=root/'runs'/f'observed-{lane}'
    test=root/'predictor-runs'/f'observed-{lane}'
    audit,_,_=read(test)
    assert audit['dma_failed_edge_count']==(9 if lane==2 else 0)
    for f in ('flash.bin','run.fwsc','pcm.raw','ram','dma.jsonl','tape.txt'):
        assert (ref/f).read_bytes()==(test/f).read_bytes(),f
    rows=[line.split(',')[1:] for line in (test/'run.log').read_text().splitlines()
          if line.startswith('dnbox-predictor,')]
    target=[row for row in rows if int(row[2])==173312 and int(row[3])==338]
    assert len(target)==2, f'target requires entry and return, got {len(target)}'
    pre,post=target
    assert pre[1]=='0200d12c' and post[1]=='0200d130'
    assert int(pre[4])==256 and int(post[4])==want
    cost=[int(x) for x in pre[6:]]
    assert len(cost)==5 and cost==[int(x) for x in post[6:]]
    def project(m,c):
        t=[0,240]; k=m&1; t[k]+=c[0]; stage=t[k]
        for j in range(1,4):
            k=m>>j&1; r=c[j]>>4
            t[k]=max(t[k]+c[j]-r,stage)+r; stage=t[k]
        t[m>>4&1]+=c[4]
        return max(t)
    print(json.dumps(dict(lane=lane,pre=pre,post=post,predictions_us={m:project(m,cost)/24 for m in (6,7,10,11)})))
