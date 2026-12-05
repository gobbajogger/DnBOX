#!/usr/bin/env python3
"""Compare already-validated native minute receipts; never synthesize missing data."""
import json,re,sys
from pathlib import Path
root=Path(sys.argv[1])
tape='76ad23e7a61bf438c0e39b177d47b533e961270308f8a65023850b928bf1b2be'
out={}
for order in ('867-900','900-867'):
    a,b=[json.loads((root/(mode+'-'+order+'.json')).read_text()) for mode in ('base','stack')]
    assert a['artifacts']['tape.txt']==b['artifacts']['tape.txt']==tape
    stages=[(root/(r['id']+'.stage')).read_text().split() for r in (a,b)]
    assert stages[0][:6]==stages[1][:6], stages
    assert a['active_scored'] in (5170,5171) and b['active_scored'] in (5170,5171)
    assert a['perf_ctl']==b['perf_ctl']=='337f4d00'
    wall_seconds=[]
    for r in (a,b):
        log=(root/r['id']/'run.log').read_text()
        m=re.search(r'^real\s+(\d+)m([\d.]+)s\s*$',log,re.M)
        assert m,m
        wall_seconds.append(int(m[1])*60+float(m[2]))
    out[order]=dict(base=a,stack=b,
        peak_delta_us=b['peak_us']-a['peak_us'],
        active_failed_delta=b['active_failed']-a['active_failed'],
        dma_arm_delta_ticks=b['epoch']['tick']-a['epoch']['tick'],
        captured_pcm_exact=a['artifacts']['pcm.raw']==b['artifacts']['pcm.raw'],
        stage=stages, wall_seconds=wall_seconds)
print(json.dumps(out,indent=2))
