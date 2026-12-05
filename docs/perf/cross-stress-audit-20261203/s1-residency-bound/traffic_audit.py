#!/usr/bin/env python3
"""Compare precise existing Pro playback opcode windows; no firmware execution."""
import gzip, hashlib, json, collections
from pathlib import Path
here=Path(__file__).resolve().parent
w=here.parent
stock=Path('/tmp/dnperf/packed-room-frame-noise/build/nightly-direct-pro/smk37/x0x.elf')
pins=('a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a',)
sha=lambda b: hashlib.sha256(b).hexdigest()
assert sha(stock.read_bytes()) in pins
cases={
 '#460+#655 @361':(w/'dnbox-655-460-baseline-owner/clean-baseline-pro-p460-655-directpair/probe-cost361-0-8500/run.log.gz',[14078531857,14114659165,17529]),
 '#656+#627 @484':(w/'dnbox-656-627-baseline-owner/packed-room-frame-noise-pro-p656-627-directpair/probe-cost484-0-8500/run.log.gz',[18185819704,18225531296,17681]),
}
groups={
 'all_possible_register_resident_ladder_reads':[(p,p+1) for p in
    (0x2007c42,0x2007c46,0x2007c58,0x2007c64,0x2007c6c)],
 'all_possible_register_resident_ladder_writes':[(p,p+1) for p in
    (0x2007ca8,0x2007cb6,0x2007cc2,0x2007cce)],
 'ladder_coefficient_loads_and_constant':[(p,p+1) for p in
    (0x2007c3e,0x2007c4a,0x2007c4e,0x2007c60)],
 'repeated_lp_mode_dispatch':[(0x2007c36,0x2007c3e)],
}
rows={}
for key,(p,pin) in cases.items():
    o=[{},{}]; seen=set(); window=None
    for raw in gzip.open(p,'rt'):
        if raw.startswith('dnbox-op-window,'):
            assert not window
            window=list(map(int,raw.split(',')[1:]))
        if not raw.startswith('dnbox-op-cost,'): continue
        _,cs,pc,ins,tick=raw.split(',')
        ci=int(cs); pc=int(pc,16); assert (ci,pc) not in seen
        seen.add((ci,pc))
        if 0x1c08000 <= pc < 0x1c147f4: pc+=0x3f8180
        old= o[ci].get(pc,(0,0))
        o[ci][pc]=(old[0]+int(ins),old[1]+int(tick))
    assert window==pin and len(seen)==pin[2]
    r=[]
    for samples in o:
        a={}
        for n,ranges in groups.items():
            ins,tick=map(sum,zip(*[(0,0),*(v for pc,v in samples.items() if any(l<=pc<h for l,h in ranges))]))
            a[n]={'instructions':ins,'eighth_cycles':tick,'model_us':round(tick/2880,3)}
        r.append(a)
    rows[key]=r
print(json.dumps(rows,indent=2))
