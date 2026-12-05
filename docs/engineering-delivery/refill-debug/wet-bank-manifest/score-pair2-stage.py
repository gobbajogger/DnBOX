import json
from pathlib import Path
from bank_load import actual_wet
for p,q in [(863,637),(637,863)]:
 d=Path(f'bank-strict-peer-rebuilt-pair2-op-pro-{p}-{q}')
 b=Path(f'bank-strict-peer-rebuilt-bank-pro-{p}-{q}')
 lx,ly=[[r for r in (x/'run.log').read_text().splitlines() if r.startswith('dnbox-callback,')] for x in (d,b)]
 assert lx[:722]==ly[:722]
 ds,rs=[[json.loads(l) for l in (x/'dma.jsonl').read_text().splitlines() if '"event":"dma_edge"' in l] for x in (d,b)]
 assert ds[:363]==rs[:363]
 a=(d/'pcm.raw').read_bytes(); assert a==(b/'pcm.raw').read_bytes()[:len(a)]
 s=next(r.split(',') for r in lx if r.startswith('dnbox-callback,start,') and r.split(',')[4]=='184320')
 e=next(r.split(',') for r in lx if r.startswith('dnbox-callback,end,') and r.split(',')[4]=='184832')
 assert e[8]=='0' and all(actual_wet(e[11+i],k) for i,k in enumerate((p,q)))
 L=[l.split(',') for l in (d/'run.log').read_text().splitlines() if l.startswith('dnbox-onset-stage,')]
 assert L and all(r[6]==s[3] and int(s[2])<=int(r[1])<int(e[2]) for r in L)
 span=[]
 for l in L:
  if l[4]!='01c3b8f0': continue
  f,job=int(l[7]),int(l[5])
  m,=[int(r[5]) for r in L if r[7]==str(f) and r[4]=='01c3b5f4']
  t=[(int(r[5]),int(r[2]),int(r[1])) for r in L if r[7]==str(f) and r[4]=='01c3b8f4']
  assert [i for i,c,a in t]==list(range(5))
  span.append(dict(frame=f,size=(job&255) or 256,job=job,mask=m,stage=[(i,c,round((a-int(s[2]))/2880,3))
              for i,c,a in t],after_core0_ready_us=round((t[4][2]-t[3][2])/2880,3)))
 assert span and sum(r['size'] for r in span)==512
 print(json.dumps(dict(order=[p,q],frame=[184320,184832],callback_us=int(e[5]),spans=span)))
