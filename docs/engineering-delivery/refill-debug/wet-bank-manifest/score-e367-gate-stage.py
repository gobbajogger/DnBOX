from pathlib import Path
from hashlib import sha256
import json
stages=[('job',0),('stage',0),('next',0),('mask',0),('next',1),('stage',1),('stage',2),('next',2),('next',3),('stage',3),('stage',4),('next',4),('next',5)]
addr={'01c3b8f0':'job','01c3b8f4':'stage','01c3b5f4':'mask','01c3b5f1':'next'}
arms=[]
for pp,qq,arm in ((p,q,a) for p,q in ((317,891),) for a in ('k2','k2-triangle-gate')):
 ref=Path(f'bank-strict-peer-rebuilt-{arm}-pro-{pp}-{qq}')
 probe=Path(f'bank-strict-peer-rebuilt-e367-{'gate' if arm=='k2-triangle-gate' else arm}-pro-{pp}-{qq}')
 assert all((probe/file).read_bytes()==(ref/file).read_bytes() for file in ('run.fwsc','flash.bin','tape.txt'))
 ls=(probe/'run.log').read_text().splitlines()
 assert 'flash: 0 erases / programs' in ls
 n,o=([l for l in (d/'run.log').read_text().splitlines() if l.startswith('dnbox-callback,')] for d in (probe,ref))
 same_cb=next((i for i,(a,b) in enumerate(zip(n,o)) if a!=b),len(n)); assert same_cb>=728
 ds,old=([json.loads(l) for l in (d/'dma.jsonl').read_text().splitlines()] for d in (probe,ref))
 same_dma=next((i for i,(a,b) in enumerate(zip(ds[:-1],old)) if a!=b),len(ds)-1)-2; assert same_dma>=367
 pcm=(probe/'pcm.raw').read_bytes()
 assert pcm and len(pcm)%2048==0 and len(ds)-3==len(pcm)//2048 and pcm==(ref/'pcm.raw').read_bytes()[:len(pcm)]
 cs,ce=[next(l.split(',') for l in n if l.startswith(f'dnbox-callback,{m},') and int(l.split(',')[4])==f) for (m,f) in [('start',185856),('end',186368)]]
 t0,t1,tf=map(int,(cs[2],ce[2],cs[10]))
 r=[]
 for l in ls:
  if not l.startswith('dnbox-onset-stage,'):continue
  _,ti,c,peer,ad,v,call,f,job,sg,mask,nj=l.split(',')
  ti,c,peer,v,call,f,job,sg,mask,nj=map(int,(ti,c,peer,v,call,f,job,sg,mask,nj))
  assert call==363 and t0<=ti<t1 and 185856<=f<186368 and c in (0,1) and ad in addr
  r.append(dict(e=addr[ad],core=c,v=v,f=f,delta_us=round((ti-t0)/2880,3),flip_us=round((ti-tf)/2880,3),peer_slice=peer,job=job,stage=sg,mask=mask,next=nj))
 assert len(r)>0 and len(r)%13==0
 assert all([(s['e'],s['v'] if s['e'] not in ('job','mask') else 0) for s in r[i:i+13]]==stages for i in range(0,len(r),13))
 arms.append(dict(order=[pp,qq],arm=arm,callback=364,frame_end=186368,exact_prefix=[len(pcm)//2048,same_cb,same_dma],before_first_flip_us=round((tf-t0)/2880,3),after_first_flip_us=round((t1-tf)/2880,3),stages=r))
def identity(x):
 return [{k:v for k,v in r.items() if k not in ('delta_us','flip_us','peer_slice')} for r in x['stages']]

for x in arms: print(json.dumps(x))
