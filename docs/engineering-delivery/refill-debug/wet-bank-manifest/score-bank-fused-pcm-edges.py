import json
from pathlib import Path
for p,q in [(657,900),(900,657)]:
    dirs=[Path(f'bank-fused-peer-reference-{a}-{p}-{q}') for a in ['stock','fused']]
    arms=[json.loads(Path(f'proof-{d.name}.json').read_text()) for d in dirs]
    event_dicts=[{r['seq']:r for r in map(json.loads,(d/'dma.jsonl').read_text().splitlines()) if r['event']=='dma_edge'} for d in dirs]
    x,y=(set(a['dma']['failed_edges']) for a in arms)
    s,t=[(d/'pcm.raw').read_bytes() for d in dirs]
    assert len(s)==len(t) and len(s)%2048==0
    ds=[i+1 for i in range(len(s)//2048) if s[2048*i:2048*(i+1)]!=t[2048*i:2048*(i+1)]]
    out={'order':[p,q],'pcm_halves':len(s)//2048, 'first_pcm_difference_ordinal':ds[0] if ds else None,
         'different_pcm_halves':len(ds),'first_incomplete_edges':[a['dma']['dma_first_failed_edge'] for a in arms],
         'first_full_lateness_us':[round((a['first_full']['end_tick']-a['first_full']['flip_tick'])/2880,3) for a in arms],
         'added_failures':sorted(y-x), 'recovered':sorted(x-y)}
    for i in sorted(x^y):
        assert len(event_dicts)==2
        assert all(i in d for d in event_dicts)
    keep=('seq','scheduled_tick','covered_bytes','retired_active_write','active_fingerprint')
    out['changed_edge_witness']={i:[{k:d[i][k] for k in keep} for d in event_dicts] for i in sorted(x^y)}
    print(json.dumps(out))
