import json
from pathlib import Path
from bank_load import actual_wet

def exact_prefix(a,b): return next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),min(len(a),len(b)))
for p,q in [(863,637),(637,863)]:
 d=Path(f'bank-bass-boundary-pro-{p}-{q}')
 b=Path(f'bank-strict-peer-rebuilt-bank-pro-{p}-{q}')
 for name in ('run.fwsc','tape.txt','flash.bin'):
  assert (d/name).read_bytes()==(b/name).read_bytes()
 L,R=[(x/'run.log').read_text().splitlines() for x in (d,b)]
 assert 'flash: 0 erases / programs' in L
 cs=[[r for r in rr if r.startswith('dnbox-callback,')] for rr in (L,R)]
 np=exact_prefix(*cs); assert np>=741
 x,y=[(t/'pcm.raw').read_bytes() for t in (d,b)]; assert x==y[:len(x)]
 ds=[[json.loads(l) for l in (t/'dma.jsonl').read_text().splitlines()] for t in (d,b)]
 e0,e1=([z for z in a if z['event']=='dma_edge'] for a in ds)
 ep=exact_prefix(e0,e1); assert ep>=365 and ds[0][-1]['event']=='dma_end'
 assert 15840000000<=ds[0][-1]['tick']<15842880000 and len(e0)==len(x)//2048
 start=next(z.split(',') for z in cs[0] if z.startswith('dnbox-callback,start,') and z.split(',')[4]=='184320')
 end=next(z.split(',') for z in cs[0] if z.startswith('dnbox-callback,end,') and z.split(',')[4]=='184832')
 assert all(actual_wet(end[11+i],v) for i,v in enumerate((p,q))) and end[8]=='0'
 s0,s1=int(start[2]),int(end[2])
 sp={}
 for z in L:
  if not z.startswith('dnbox-bass-boundary,'):continue
  _,t,spent,core,tag,pc,cb,frame,arg,stage,mask,nxt=z.split(',')
  t,spent,core,cb,frame,arg,stage,mask,nxt=map(int,(t,spent,core,cb,frame,arg,stage,mask,nxt))
  assert cb==int(start[3]) and frame in (184320,184576) and s0<=t<s1 and mask==10 and arg&255==0
  k=sp.setdefault(frame,{})
  if tag.startswith('kit808_'): assert core==1
  key=f'{core}_{tag}'; assert key not in k
  k[key]=dict(t=t,spent=spent,prestage=stage,next=nxt,pc=pc)
 for frame, rows in sorted(sp.items()):
  stage={}
  for l in L:
   if not l.startswith('dnbox-onset-stage,'):continue
   _,t,c,local,addr,v,cb,f,*_=l.split(',')
   if int(f)==frame and addr=='01c3b8f4':
    stage[int(v)]=[int(t),int(c),int(local)]
  assert list(stage)==list(range(5)) and [stage[i][1] for i in range(1,5)]==[0,1,0,1]
  assert set(rows)=={f'{c}_{mark}' for c in (0,1) for mark in ('render_start','render_done','bass_wait_enter','bass_mix_enter')}|{'1_kit808_wait_enter','1_kit808_mix_enter'}
  for c in (0,1):
   assert [rows[f'{c}_{tag}']['t'] for tag in ('render_start','render_done','bass_wait_enter','bass_mix_enter')]==sorted(rows[f'{c}_{tag}']['t'] for tag in ('render_start','render_done','bass_wait_enter','bass_mix_enter'))
  ms=lambda t:round((t-s0)/2880,3)
  vals={k:dict(**v,t_relative_us=ms(v['t'])) for k,v in rows.items()}
  print(json.dumps(dict(order=[p,q],frame=frame,callback_us=int(end[5]),exact_prefix=[np,len(x)//2048,ep],
   markers=vals,stage_relative_us={str(k):ms(v[0]) for k,v in stage.items()},
   b_launch_after_a_us=round((rows['1_render_start']['t']-rows['0_render_start']['t'])/2880,3),
   b_render_done_after_a_commit_us=round((rows['1_render_done']['t']-stage[3][0])/2880,3),
   b_wait_enter_to_mix_us=round((rows['1_bass_mix_enter']['t']-rows['1_bass_wait_enter']['t'])/2880,3))))
 assert len(sp)==2
