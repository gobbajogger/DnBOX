import json
from pathlib import Path
from bank_plan_readback import parse_row,plan_cost
for p,q in [(891,317),(317,891)]:
    d=Path(f'bank-strict-peer-rebuilt-plan-readback-pro-{p}-{q}')
    r=Path(f'bank-strict-peer-rebuilt-order-stage-pro-{p}-{q}')
    for n in ('run.fwsc','flash.bin','pcm.raw','dma.jsonl','ram','tape.txt'):
        assert (d/n).read_bytes()==(r/n).read_bytes(),(p,q,n)
    sx,rx=[(x/'run.log').read_text().splitlines() for x in (d,r)]
    match=lambda lines:[x for x in lines if x.startswith(('dnbox-callback,','dnbox-onset-stage,'))]
    assert match(sx)==match(rx)
    rows=[parse_row(x) for x in sx if x.startswith('dnbox-plan-cost,')]
    assert [x[1:3] for x in rows]==[(361,184832),(361,185088)]
    assert all((x[3]&255)==0 and x[0]>0 for x in rows)
    out=[]
    for tick,cb,frame,arg,previous,cost in rows:
        observed=[int(e.split(',')[5]) for e in sx if e.startswith('dnbox-onset-stage,') and e.split(',')[4]=='01c3b5f4' and int(e.split(',')[7])==frame]
        assert len(observed)==1
        observed=observed[0]
        scores={}
        for label,c in [('all_active',cost),('break_idle',cost[:4]+(0,))]:
            sc={m:plan_cost(m,c) for m in (11,10,7,6)}
            best=min(sc,key=sc.get)
            scores[label]={'candidate_costs':sc,'best':best,'previous_cost':plan_cost(previous,c),
                           'would_change_on_cost_alone':sc[best]*16<plan_cost(previous,c)*15}
        out.append(dict(frame=frame,prior_mask=previous,observed=observed,estimate=cost,ordered_sum=scores))
    print(json.dumps(dict(order=[p,q],spans=out)))
