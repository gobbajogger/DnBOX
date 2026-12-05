import json
from pathlib import Path
import sys

def sample(folder):
    raw=[json.loads(l) for l in (folder/'dma.jsonl').read_text().splitlines()]
    edges={x['seq']:x for x in raw if x['event']=='dma_edge'}
    by_tick={(x['scheduled_tick'],x['active_half']):i for i,x in edges.items()}
    logs=[l.split(',') for l in (folder/'run.log').read_text().splitlines() if l.startswith('dnbox-callback,')]
    ends={int(r[3]):r for r in logs if r[1]=='end'}
    at_edge={}
    by_frame={}
    for s in logs:
        if s[1]!='start':continue
        ix=by_tick.get((int(s[10]),int(s[9])^1))
        e=ends.get(int(s[3])+1)
        if ix is None or e is None:continue
        assert ix not in at_edge and (int(s[4]),int(e[4])) not in by_frame
        row=dict(frame=[int(s[4]),int(e[4])],edge=ix,elapsed_us=int(e[5]),guard=int(e[8]),
                 pcm_bytes=edges[ix]['covered_bytes'],lanes_start=s[11:],lanes_end=e[11:],
                 callback_to_flip_us=round((int(e[2])-int(s[10]))/2880,3))
        at_edge[ix]=row
        by_frame[tuple(row['frame'])]=row
    return edges,at_edge,by_frame

model=sys.argv[1]
for l in Path(f'pair2-k2-{model}-comparison.jsonl').read_text().splitlines():
 x=json.loads(l)
 p,q=x['order']
 a,b=[sample(Path(f'bank-strict-peer-rebuilt-{arm}-{model}-{p}-{q}')) for arm in ('bank','k2')]
 for i in x['added']:
    n0,n1=a[1].get(i),b[1].get(i)
    ref=a[2].get(tuple(n1['frame'])) if n1 else None
    changed=b[2].get(tuple(n0['frame'])) if n0 else None
    def match(a,b):
        return bool(a and b and all(a[k]==b[k] for k in ('frame','guard','lanes_start','lanes_end')))
    print(json.dumps(dict(model=model,order=[p,q],physical=i,original_at_physical=n0,new_at_physical=n1,
      same_payload_at_physical=match(n0,n1),original_for_new_frame=ref,alternate_for_old_frame=changed,
      same_payload_for_new_frame=match(ref,n1),same_payload_for_old_frame=match(n0,changed),
      dma_bytes=[a[0][i]['covered_bytes'],b[0][i]['covered_bytes']])))
