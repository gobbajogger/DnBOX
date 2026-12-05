import collections
import hashlib
import json
from pathlib import Path
import sys

root=Path(sys.argv[1]); obs=root/'equivalence-0-8500'; ref=root/'witness-0-8500'
h={}
for k in ('ram.bin','flash.bin','dac.s16le','dma.jsonl'):
    b=(obs/k).read_bytes()
    assert b==(ref/k).read_bytes(), k
    h[k]=hashlib.sha256(b).hexdigest()
rows=[]
for l in (obs/'run.log').open():
    if l.startswith('dnbox-arp-equivalence,'):
        t,valid,n,first,room,delay=map(int,l.rstrip().split(',')[1:])
        rows.append(dict(tick=t,valid=bool(valid),part_bytes_differ=n,first_difference=first,room_bytes_differ=room,delay_bytes_differ=delay))
assert rows and all(x['tick']<y['tick'] for x,y in zip(rows,rows[1:]))
a=max(map(json.loads,Path(sys.argv[2]).open()),key=lambda q:q['last_us'])
edges={q['seq']:q['scheduled_tick'] for q in map(json.loads,(ref/'dma.jsonl').open()) if q['event']=='dma_edge'}
base=edges[a['seq']-1]
def span(v):
    t=base+round(v['begin']*2880)
    row=max((r for r in rows if r['tick']<=t+2),key=lambda d:d['tick'])
    assert t-row['tick']<28800, (t,row)
    return {**row,'frames':v['frames'],'start_to_argument_us':round((t-row['tick'])/2880,3)}
worst=[span(v) for v in a['spans']]
assert len({v['tick'] for v in worst})==len(worst)
valids=[r for r in rows if r['valid']]
exact=[r for r in valids if not any(r[k] for k in ('part_bytes_differ','room_bytes_differ','delay_bytes_differ'))]
print(json.dumps(dict(
    raw_output_sha=h,span_count=len(rows),validated_layout_count=len(valids),exact_all_state_count=len(exact),
    worst_edge=a['seq'],worst_spans=worst
),indent=2))
