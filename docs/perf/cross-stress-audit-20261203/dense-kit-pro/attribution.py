#!/usr/bin/env python3
"""Attribute actual callback duration and target bank; never infer an absent refill."""
import ast,bisect,gzip,json,sys
from pathlib import Path
d=Path(sys.argv[1]);s=d/'attributed'
data=[json.loads(l) for l in (s/'dma.jsonl').open()]
assert data[-1]['event']=='dma_end' and data[-1]['last_seq']==671
edges=[x for x in data if x['event']=='dma_edge']
times=[x['observed_tick'] for x in edges]
names=[x['name'] for x in json.loads((d/'schema.json').read_text())]+['in_audio','irq_half','xruns','last_us','first_a','first_b']
active=None; callbacks=[]; postponed=0
def six(row,lane):
    return sorted(row[f'v{lane}_{i}_root'] for i in range(6))==[48,52,55,59,62,65] and all(row[f'v{lane}_{i}_stage']==1 for i in range(6))
with gzip.open(s/'run.stage.gz','rt') as f:
    for line in f:
        if not line.startswith('dnbox-stage '):continue
        _,t,a,e,v=line.split(maxsplit=4); t=int(t);a=int(a,16);v=ast.literal_eval(v)
        assert len(v)==len(names), 'observer shape'
        o=dict(zip(names,v))
        if a==0x1c7c0e8:
            if o['in_audio']:
                assert active is None, 'nested callback'
                active=dict(open_tick=t,irq_start=o['irq_half'],xruns_start=o['xruns'],stage0=[],near_hit_states=[],writes=[])
            elif active is not None:
                active.update(close_tick=t,irq_end=o['irq_half'],xruns_end=o['xruns'],last_us=o['last_us'])
                callbacks.append(active);active=None
        elif active is not None and a in (0x1c484bc,0x1c494bc):
            active['writes'].append((t,(a-0x1c484bc)//4096))
        elif active is not None and a==0x1c3b8f4:
            if o['stage']==0:
                active['stage0'].append((t,o['stage_arg']&255 or 256,six(o,0) and six(o,1)))
            elif o['stage'] in (1,2,3,4):
                kit9=all(0<o[f'909_{k}']<0x80000000 for k in ('bd','sd','lt','mt','ht','rs','cp','ch','oh','cr','rd'))
                kit8=all(0<o[f'808_{k}'] for k in ('bd','sd','lt','mt','ht','rs','cp','cb','cy','ch','oh'))
                if kit9 and kit8 and six(o,0) and six(o,1):
                    active['near_hit_states'].append(t)
        elif a==0x1c3b6f8 and active is None and callbacks:
            c=callbacks[-1]; c['postclose_xrun_delta']=o['xruns']-c['xruns_end']
for c in callbacks:
    assert c['open_tick']<c['close_tick'] and c['irq_end']==c['irq_start']+1
    c['wall_us']=round((c['close_tick']-c['open_tick'])/2880,3)
    c['frame_count']=sum(s[1] for s in c['stage0'])
    banks={x[1] for x in c['writes']}
    i=bisect.bisect_right(times,c['open_tick'])-1
    c['physical_prior_edge']=edges[i]['seq'] if i>=0 else None
    c['open_after_prior_edge_us']=round((c['open_tick']-times[i])/2880,3) if i>=0 else None
    if len(banks)==1:
        b=banks.pop()
        target=next((e for e in edges[i+1:] if e['active_half']==b),None)
        if target is not None:
            c['physical_bank_target']={k:target[k] for k in ('seq','scheduled_tick','observed_tick','active_half','complete','first_write_tick') if k in target}
            c['late_to_target_us']=round((c['close_tick']-target['scheduled_tick'])/2880,3)
            c['bounded_ordinary_target']=(target['seq']==edges[i]['seq']+1 and 0<=c['open_after_prior_edge_us']<=80) if i>=0 else False
otherwise=[c for c in callbacks if c['near_hit_states']]
print(json.dumps(dict(captured_closed_callbacks=len(callbacks),max_reported_us=max(c['last_us'] for c in callbacks),
             max_callbacks=[c for c in callbacks if c['last_us']==max(k['last_us'] for k in callbacks)],
             dense_examples=[c for c in otherwise if c['physical_prior_edge'] in (346,347,348,508,509,510)],
             uncertainty='Bank association only from stores to bank first word. Delayed/coalesced callbacks are not baseline lockstep; absence is not zero timing.'),indent=2))
