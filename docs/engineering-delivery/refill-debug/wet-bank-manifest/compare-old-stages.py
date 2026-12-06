from pathlib import Path
import json
from collections import Counter
d=Path(__file__).resolve().parent
stock,cand=(json.loads(s) for s in (d/'old-stage-receipt.jsonl').read_text().splitlines())
assert [stock['arm'],cand['arm']]==['stock','candidate']
def keys(r):
    counts=Counter()
    for entry in r['events']:
        k=tuple(entry[x] for x in ('frame','core','event','val','job_arg','stage_before','mask','next'))
        counts[k]+=1
        yield (*k,counts[k]),entry
old=dict(keys(stock))
new=dict(keys(cand))
assert not old.keys()-new.keys() and not new.keys()-old.keys(), (old.keys()-new.keys(),new.keys()-old.keys())
assert list(old)==list(new)
for k in old:
    s,a=old[k],new[k]
    if s['event']=='next' and s['val'] not in (1,3,5):continue
    print(json.dumps(dict(frame=s['frame'],core=s['core'],event=s['event'],value=s['val'],
      stock_elapsed_us=s['elapsed_us'],candidate_elapsed_us=a['elapsed_us'],
      elapsed_delta_us=round(a['elapsed_us']-s['elapsed_us'],3),
      stock_headroom_us=s['to_flip_us'],candidate_headroom_us=a['to_flip_us'],
      shift_toward_flip_us=round(s['to_flip_us']-a['to_flip_us'],3),
      timestamp_kind='parent slice anchor (peer)' if s['core'] else 'core0 write')))
print(json.dumps(dict(stock_margin_us=stock['schedule_margin_us'],candidate_margin_us=cand['schedule_margin_us'])))
