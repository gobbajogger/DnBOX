#!/usr/bin/env python3
"""Compare already-validated 60-second receipts; the independent scorer is mandatory."""
import hashlib,json,re,sys
from pathlib import Path
p=Path(sys.argv[1])
modes=('stack','alltogether','all-sram')
orders=('867-900','900-867')
tape='76ad23e7a61bf438c0e39b177d47b533e961270308f8a65023850b928bf1b2be'
out={}
for o in orders:
    rs={m:json.loads((p/(m+'-'+o+'.json')).read_text()) for m in modes}
    rs['sram_active_ram']=json.loads((p/('all-sram-'+o+'-rampatch.json')).read_text())
    for m in modes:
        r=rs[m]
        assert r['active_scored'] in (5170,5171) and r['artifacts']['tape.txt']==tape
        assert r['perf_ctl']=='337f4d00'
        r['stage']=(p/(r['id']+'.stage')).read_text().split()
        r['wall_clock']=re.search(r'^real\s+(\S+)$',(p/r['id']/'run.log').read_text(),re.M)[1]
    assert len({tuple(rs[m]['stage'][:6]) for m in modes})==1
    assert rs['all-sram']['artifacts']['ram']==rs['sram_active_ram']['ram_sha256']
    assert rs['all-sram']['artifacts']['run.fwsc']==rs['sram_active_ram']['package_sha256']
    rs['pairwise_pcm_exact']=[rs[a]['artifacts']['pcm.raw']==rs[b]['artifacts']['pcm.raw']
        for a,b in zip(modes,modes[1:])]
    out[o]=rs
print(json.dumps(out,indent=2))
