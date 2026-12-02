import hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1]); obs=root/'pairentry-0-8500'; ref=root/'witness-0-8500'
h={}
for k in ('ram.bin','flash.bin','dac.s16le','dma.jsonl'):
    b=(obs/k).read_bytes()
    assert b==(ref/k).read_bytes(),k
    h[k]=hashlib.sha256(b).hexdigest()
rows=[]
for l in (obs/'run.log').open():
    assert not l.startswith('dnbox-pair-entry-unexpected'),l
    if l.startswith('dnbox-pair-entry,'):
        t,a,b,an,bn,valid,exact=map(int,l.strip().split(',')[1:])
        if a or b:
            rows.append(dict(tick=t,calls=[a,b],frames=[an,bn],valid=bool(valid),exact=bool(exact)))
assert rows and all(x['tick']<y['tick'] for x,y in zip(rows,rows[1:]))
good=[r for r in rows if r['valid'] and r['exact']]
if sys.argv[2]=="negative":
    assert not good
    print(json.dumps(dict(raw_output_sha=h,observed=len(rows),valid_count=sum(x['valid'] for x in rows),exact_count=0),indent=2))
else:
    peak=max(map(json.loads,Path(sys.argv[2]).open()),key=lambda x:x['last_us'])
    edges={q['seq']:q['scheduled_tick'] for q in map(json.loads,(ref/'dma.jsonl').open()) if q['event']=='dma_edge'}
    start=edges[peak['seq']-1]
    worst=[]
    for v in peak['spans']:
        t=start+round(v['begin']*2880)
        row=max((r for r in rows if r['tick']<=t+2),key=lambda x:x['tick'])
        assert t-row['tick']<28800 and v['frames']==row['frames'][0],(t,row)
        worst.append(row)
    assert len({v['tick'] for v in worst})==len(worst)
    print(json.dumps(dict(raw_output_sha=h,observed=len(rows),valid_count=sum(x['valid'] for x in rows),exact_count=len(good),worst_edge=peak['seq'],worst_spans=worst),indent=2))
