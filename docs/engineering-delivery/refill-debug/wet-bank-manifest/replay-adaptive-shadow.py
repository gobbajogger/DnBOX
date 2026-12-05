"""Keep every real test case held out from its own training inputs."""
from dataclasses import asdict
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'adaptive-policy'))
from adaptive_shadow import PairedObservation, RouteSample, recommend

def bundle(x):
    st=x['state_key']
    def route(r):
        return RouteSample(st,r['mask'],r['callback_us'],r['guard_active'],r['dma_miss'])
    return PairedObservation(x['pair_id'],route(x['current']),route(x['alternate']),comparable=True)

if __name__=='__main__':
    rows=[json.loads(l) for l in Path('adaptive-shadow-fixtures.jsonl').read_text().splitlines()]
    assert len(rows)==3 and len({r['pair_id'] for r in rows})==3
    for x in rows:
        meta=x['current']; stock,alt=x['masks']
        train=[bundle(y) for y in rows if y['pair_id']!=x['pair_id']]
        result=recommend(state_key=x['state_key'],allowed_mask=x['legal_job_mask'],stock_mask=stock,
                         alternative_mask=alt,guard_active=meta['guard_active'],observations=train)
        assert result.mask==stock and result.reason in ('insufficient_pairs','guard_active')
        print(json.dumps(dict(pair=x['order'],frame=x['frame'],stock_mask=stock,alternate_mask=alt,
             stock_callback_us=meta['callback_us'],alternate_callback_us=x['alternate']['callback_us'],
             alternate_missed=x['alternate']['dma_miss'],decision=asdict(result))))
