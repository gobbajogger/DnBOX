from pathlib import Path
from fractions import Fraction
import json,sys
stage,tape=map(Path,sys.argv[1:])
block=json.loads((stage/'pro.peak').read_text().split('\n',1)[1])
trace=[json.loads(l) for l in (tape/'dma.jsonl').read_text().splitlines()]
hz=next(t['hz'] for t in trace if t['event']=='dma_witness')
prior=next(t['scheduled_tick'] for t in trace if t.get('seq')==block['seq']-1)
expect=[(prior+int(Fraction(str(span['begin']))*hz/1000000),span['frames']) for span in block['spans']]
rows=[]
for l in (tape/'run.log').read_text().splitlines():
 if not l.startswith('dnbox-pair-entry,'):continue
 _,*f=l.split(',')
 rows.append(list(map(int,f)))
def one(t,n):
 scope=[x for x in rows if 0<=t-x[0]<28800 and x[3]==x[4]==n]
 assert len(scope)==1 and scope[0][5:]==[1,1], (t,scope)
 return {"input":scope[0], "before_publication_ticks":t-scope[0][0]}
assert len(rows)==202 and all(x[5:]==[1,1] for x in rows)
print(json.dumps(dict(model='pro',seq=block['seq'],scoped_valid=len(rows),scoped_equal=len(rows),peak_native_entries=[one(t,n) for t,n in expect]),indent=2))
