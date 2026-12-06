"""Compare failed DMA edges and captured PCM without crossing runner identities."""
import json
import sys
from pathlib import Path

for lane in map(int,sys.argv[1:]):
    row=json.loads(Path(f'fused-peer-rebuilt-held-{lane}-comparison.json').read_text())
    a,b=row['stock'],row['fused']
    assert a['dma_scored_halves']==b['dma_scored_halves']
    ma,mb=(set(x['failed_edges']) for x in (a,b))
    ea,eb=(dict((r['seq'],r) for r in map(json.loads,Path(f'replay-{name}-fused-peer-rebuilt-held-{lane}/dma.jsonl').read_text().splitlines()) if r['event']=='dma_edge') for name in ('stock','fused'))
    ck=lambda x:[x['covered_bytes'],x['retired_active_write']]
    first_changed=min(ma^mb) if ma!=mb else None
    first_miss=min(ma|mb) if ma or mb else None
    rec={'order':[lane,1767-lane],'runner_sha256':row['runner_sha256'],'peak_us':[a['peak_us'],b['peak_us']],
         'misses':[len(ma),len(mb)],'scored':a['dma_scored_halves'],'late':[a['late'],b['late']],
         'guard':[a['guard'],b['guard']],'pre_guard_load':[a['exact_full_unguarded'],b['exact_full_unguarded']],
         'first_miss':first_miss,'first_pcm_diff':row['first_pcm_half_diff'],
         'first_changed_edge':first_changed,'first_changed_coverage':[ck(ea[first_changed]),ck(eb[first_changed])] if first_changed else None,
         'edge_739': [ck(ea[739]),ck(eb[739])], 'edge_739_failed':[739 in ma,739 in mb],
         'added_misses':sorted(mb-ma),'recovered':sorted(ma-mb)}
    print(json.dumps(rec))
