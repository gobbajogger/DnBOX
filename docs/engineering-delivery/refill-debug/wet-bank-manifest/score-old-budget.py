import json
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parent
def lines(run,key):
    return [s.split(',') for s in (run/'run.log').read_text().splitlines() if s.startswith(key+',')]
prior={r['arm']:r for r in map(json.loads,(root/'old-stage-receipt.jsonl').read_text().splitlines())}
for arm in ('stock','candidate'):
    of=root/f'replay-{arm}-xip'
    on=root/f'replay-{arm}-budget'
    for fname in prior[arm]['artifact_hashes']:
        assert (of/fname).read_bytes()==(on/fname).read_bytes(),(arm,fname)
    for kind in ('dnbox-onset-stage','dnbox-callback','dnbox-xip-miss'):
        assert lines(of,kind)==lines(on,kind),(arm,kind)
    rows=lines(on,'dnbox-peer-budget')
    assert rows
    intervals=[]
    entry=body=None
    for _,kind,t,*f in rows:
        t=int(t)
        if kind=='enter':
            assert entry is None
            cycles,debt,pc,stage,job,until=f
            entry=dict(tick=t,offered=int(cycles),debt_start=int(debt),pc=pc,stage=int(stage),job=int(job),until=int(until))
            assert entry['offered']<=1<<20 and entry['stage']<2
        elif kind=='body':
            assert entry and body is None and entry['tick']==t
            budget,left,stop=f
            body=dict(budget=int(budget),left=int(left),stop=stop)
        elif kind=='leave':
            assert entry and entry['tick']==t
            used,debt,pc,stage,job=f
            used,debt,stage,job=map(int,(used,debt,stage,job))
            if body:
                assert used==body['budget']-body['left'] and body['budget']==entry['offered']-min(entry['offered'],entry['debt_start'])
                charged=used+debt-entry['debt_start']+(entry['offered']-body['budget'])
                assert charged>=used
            else:
                assert used==0 and debt<=entry['debt_start']
                body=dict(budget=0,left=0,stop='wrapper_only')
                charged=0
            intervals.append(dict(**entry,**body,used=used,charged=charged,debt_end=debt,end_pc=pc,end_stage=stage,end_job=job))
            entry=body=None
        else:
            raise ValueError(kind)
    assert entry is None and body is None and len(intervals)>5
    transitions=[r for r in intervals if r['end_stage']==2]
    # Mixing can commit 808 then advance the peer job within a slice, but Bass A
    # cannot commit until the peer returns to core 0.
    assert len(transitions)==1 and transitions[-1] is intervals[-1],(arm,transitions)
    pub=next(r for r in prior[arm]['events'] if r['frame']==194816 and r['event']=='stage' and r['val']==2)
    assert pub['soc_tick']==transitions[0]['tick']
    totals={v:sum(r[v] for r in intervals) for v in ('offered','budget','used','charged','left')}
    stops={why:dict(calls=sum(row['stop']==why for row in intervals),unused_ticks=sum(row['left'] for row in intervals if row['stop']==why))
           for why in sorted({r['stop'] for r in intervals})}
    print(json.dumps(dict(arm=arm,first_tick=intervals[0]['tick'],found_808_publish=pub,counts=totals,stops=stops,
      calls=len(intervals),debt_initial=intervals[0]['debt_start'],debt_final=transitions[0]['debt_end'])))
    (root/f'old-peer-budget-{arm}.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in intervals))
