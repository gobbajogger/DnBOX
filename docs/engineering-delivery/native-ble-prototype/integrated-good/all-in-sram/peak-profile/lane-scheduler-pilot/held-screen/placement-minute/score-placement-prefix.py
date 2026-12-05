#!/usr/bin/env python3
"""Diagnostic prefix only: never treats an open DMA witness as a completed run."""
import json,sys
from pathlib import Path
w=Path(sys.argv[1])
def read(o):
 p=w/f'placement-{o}'
 data=(p/'dma.jsonl').read_bytes().rsplit(b'\n',1)[0].splitlines()
 h,*tail=[json.loads(line) for line in data]
 rate=h['hz']; unit=rate//2880000000
 assert rate in (2880000000,5760000000) and h['bank_bytes']==4096
 arms=[e for e in tail if e['event']=='dma_epoch']
 assert len(arms)==1 and arms[0]['reason']=='arm' and arms[0]['geometry_ok']
 edges=[e for e in tail if e['event']=='dma_edge']
 assert all(e['seq']==i and e['epoch']==arms[0]['epoch'] and e['geometry_ok'] and not e['trace_gap'] and
            e['scheduled_tick']==arms[0]['tick']+i*33423360*unit and
            e['active_address']==h['abuf_address']+4096*e['active_half'] and
            e['retired_half']==(e['active_half']^1) and e['observed_tick']>=e['scheduled_tick']
            for i,e in enumerate(edges,1))
 assert all(a['retired_half']==b['active_half'] and a['observed_tick']<=b['observed_tick'] for a,b in zip(edges,edges[1:]))
 bad=set()
 for e,after in zip(edges,edges[1:]):
    if e['priming']:continue
    if e['covered_bytes']<4096 or (e['covered_bytes'] and e['last_write_tick']>=e['scheduled_tick']) or after['retired_active_write'] or after['retired_fingerprint']!=e['active_fingerprint']:
      bad.add(e['seq'])
 intervals={}
 for lo in (4500,19500,34500,49500):
    hi=lo+15000
    if edges[-1]['scheduled_tick']<hi*rate//1000:break
    covered=[e['seq'] for e in edges if lo*rate//1000<=e['scheduled_tick']<hi*rate//1000]
    assert len(covered) in (1292,1293)
    intervals[lo]={'scored':len(covered),'failed':sum(x in bad for x in covered)}
 return {'through_ms':edges[-1]['scheduled_tick']*1000//rate,'intervals':intervals,'epoch':arms[0]['tick']}
out={o:read(o) for o in ('867-900','900-867')}
print(json.dumps({'scope':'complete prefix bins only; footer and terminal state not yet verified','arms':out},indent=2))

