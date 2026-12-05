from pathlib import Path
import json
from bank_plan_readback import parse_row,plan_cost
from bank_clock import DMA_PERIOD
from bank_load import actual_wet

for p,q,f,edge in ((17,346,186368,369),(346,17,185856,367)):
    s=Path(f'bank-strict-peer-rebuilt-order-near-pro-{p}-{q}')
    b=Path(f'bank-strict-peer-rebuilt-bank-pro-{p}-{q}')
    for n in ('run.fwsc','flash.bin','tape.txt'):
        assert (s/n).read_bytes()==(b/n).read_bytes(),(p,n)
    a,z=[(x/'run.log').read_text().splitlines() for x in (s,b)]
    assert 'flash: 0 erases / programs' in a
    logs=[[l for l in x if l.startswith('dnbox-callback,')] for x in (a,z)]
    n=next((i for i,(x,y) in enumerate(zip(*logs)) if x!=y),len(logs[0]))
    assert n>=741
    start=next(l.split(',') for l in logs[0] if l.startswith('dnbox-callback,start,') and int(l.split(',')[4])==f)
    end=next(l.split(',') for l in logs[0] if l.startswith('dnbox-callback,end,') and int(l.split(',')[4])==f+512)
    assert int(end[3])==int(start[3])+1 and start[8]==end[8]=='1'
    assert actual_wet(end[11],p) and actual_wet(end[12],q)
    ds,ref=[[json.loads(l) for l in (x/'dma.jsonl').read_text().splitlines()] for x in (s,b)]
    pc,rc=[(x/'pcm.raw').read_bytes() for x in (s,b)]
    assert len(pc)%2048==0 and pc==rc[:len(pc)] and 15840000000<=ds[-1]['tick']<15842880000
    ed,prior=([o for o in x if o['event']=='dma_edge'] for x in (ds,ref))
    arm,=[o['tick'] for o in ds if o['event']=='dma_epoch']
    assert len(ed)==len(pc)//2048==(ds[-1]['tick']-arm)//DMA_PERIOD
    k=next((i for i,(x,y) in enumerate(zip(ed,prior)) if x!=y),len(ed))
    assert k>=edge and ed[edge-1]['seq']==edge and int(start[10])==ed[edge-1]['scheduled_tick']
    assert ed[edge-1]['covered_bytes']==2048
    estimates={parse_row(row)[2]:parse_row(row) for row in a if row.startswith('dnbox-plan-cost,')}
    stage_rows=[x.split(',') for x in a if x.startswith('dnbox-onset-stage,')]
    spans=[]
    for r in stage_rows:
        if r[4]!='01c3b8f0':continue
        t,cb,f0,arg=map(int,(r[1],r[6],r[7],r[5]))
        assert cb==int(start[3]) and f<=f0<f+512
        st=[x for x in stage_rows if int(x[7])==f0]
        observed,=[int(x[5]) for x in st if x[4]=='01c3b5f4']
        stages=[(int(x[5]),int(x[2]),int(x[1])) for x in st if x[4]=='01c3b8f4']
        assert [i for i,c,tick in stages]==list(range(5))
        if f0 in estimates:
            te,ce,fe,arge,prev,cost=estimates[f0]
            assert (t,cb,f0,arg)==(te,ce,fe,arge)
            prediction={m:plan_cost(m,cost) for m in (6,7,10,11)}
        else:
            prev=cost=prediction=None
        spans.append(dict(frame=f0,arg=arg,n=(arg&255) or 256,prior=prev,observed=observed,cost=cost,
                          predicted=prediction,stages=stages,plan_sample_tick=t,
                          peer_gap_us=round((stages[4][2]-stages[3][2])/2880,3)))
    assert spans and spans[0]['frame']==f and sum(row['n'] for row in spans)==512
    print(json.dumps(dict(order=[p,q],frame=f,edge=edge,callback=[int(start[3]),int(end[3])],
                          late_completion_us=round((int(end[2])-int(start[10]))/2880,3),
                          exact_prefix=[n,len(pc)//2048,k],spans=spans)))
