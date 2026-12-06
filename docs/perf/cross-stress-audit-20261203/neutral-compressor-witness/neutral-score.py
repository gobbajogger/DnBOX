from collections import defaultdict,Counter
import json,re,sys
pending={}
counts=defaultdict(Counter)
f32finite=lambda x:(x&0x7fffffff)<0x7f800000
normzero=lambda x:(x&0x7fffffff)==0 or (x&0x7f800000)!=0
nonneg=lambda x:x<0x7f800000
for line in sys.stdin:
 if line.startswith(('neutral-target','neutral-invalid')):raise ValueError(line.rstrip())
 if not line.startswith('neutral-raw,'):continue
 pre,car,star=re.split(r',\[',line.rstrip())
 _,core,stage,scalar,ret,own,target,refresh,a,b=pre.split(',')
 core,stage,scalar,ret,refresh=map(int,(core,stage,scalar,ret,refresh))
 a,b=map(lambda s:int(s,16),(a,b))
 list16=lambda x:[int(w,16) for w in x.rstrip(']').split(', ')]
 coef,st=list16(car),list16(star)
 assert len(st)==8 and len(coef)==6
 assert own in ('1c61e88','1c63368')
 k=f'core{core}:{own}:stage{stage}:'+('twin' if scalar else 'stereo')
 c=counts[k]
 if not ret:
  assert core not in pending or pending[core][0]==k, (core,pending.get(core))
  c['calls']+=1;c['refresh_calls']+=refresh
  channels=[st[:4]]+([] if scalar else [st[4:]])
  sig=':'.join(f'{x:08x}' for x in coef)
  c['coefficient_signature_'+sig]+=1
  zero=coef[:4]==[0]*4
  finite_coef=(nonneg(coef[5]) and f32finite(coef[4]))
  c['zero_effective_coef']+=zero and finite_coef
  canonical=zero and finite_coef and all(t[1]==0 and t[3]==0x3f800000 and nonneg(t[0]) and nonneg(t[2]) for t in channels)
  ins=[a]+([] if scalar else [b])
  normal=all(f32finite(t) and normzero(t) for t in ins)
  c['canonical_state']+=canonical;c['normal_or_zero_inputs']+=normal
  c['admitted']+=canonical and normal
  c['admitted_refresh']+=canonical and normal and refresh
  pending[core]=(k,canonical and normal,ins,channels,refresh)
 else:
  prev=pending.pop(core,None)
  if prev is None:c['unmatched_return']+=1;continue
  key,ok,ins,prestate,was_refresh=prev
  assert key==k,(key,k)
  c['matched_return']+=1
  if not ok:continue
  lanes=[st[:4]]+([] if scalar else [st[4:]])
  outputs=[a]+([] if scalar else [b])
  c['exact_neutral_output']+=outputs==ins
  if outputs!=ins:c['signed_zero_only_output_delta']+=all(((x^y)==0 or (x&0x7fffffff)==(y&0x7fffffff)==0) for x,y in zip(outputs,ins))
  c['exact_terminal_projection_invariant']+=all(q[0]==(x&0x7fffffff) and q[1]==0 and q[3]==0x3f800000 and (was_refresh or q[2]==p[2]) for q,x,p in zip(lanes,ins,prestate))
if not counts:raise ValueError('no tracked calls')
print(json.dumps(dict(cells={k:dict(c) for k,c in counts.items()}, pending_at_window_end=list(pending)),indent=2))
