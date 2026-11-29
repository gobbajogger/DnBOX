#!/usr/bin/env python3
"""Compare paired pinned #518 replays without equating counters with missed banks."""
import hashlib,json,re,sys
from pathlib import Path

def snapshot(d):
    base=d/'bare'; trace=d/'trace'
    a,b=(json.loads((d/f'{n}-receipt.json').read_text()) for n in ('bare','trace'))
    assert a==b, "Trace altered firmware/PCM receipt"
    assert a['all_parts_state_witness'] and a['wet_state_witness'] and len(a['gates'])==6
    for path in ['flash.bin','bench.fwsc','work/audio.raw','ram.bin']:
        assert (base/path).read_bytes()==(trace/path).read_bytes(), f"Trace altered {path}"
    log=(trace/'run.log').read_text()
    edges=[int(x) for x in re.findall(r'^half \d+ ms (\d+)$',log,re.M)]
    assert len(edges)>2 and all(a<b for a,b in zip(edges,edges[1:]))
    raw=(base/'work/audio.raw').read_bytes()
    bank=512*4
    def matches(phase):
        return sum(raw[i:i+bank]==raw[i-2*bank:i-bank] and any(raw[i:i+bank])
                   for i in range(2*bank+4*phase,len(raw)-bank+1,bank))
    all_phases=[matches(p) for p in range(512)]
    assert a['xruns']==a['late'], 'Two counter aliases disagree'
    return dict(peak_us=a['peak_us'], late_services=a['late'],completed_services=a['halves'],
                dma_edges=len(edges),edge_minus_completion=len(edges)-a['halves'],
                repeated_spans=a['stale_spans'],repeated_frames=a['stale_frames'],
                aligned_repeats_min=min(all_phases),aligned_repeats_max=max(all_phases),
                pcm_sha256=hashlib.sha256(raw).hexdigest(),trace_noninterference=True),edges

old,new=map(Path,sys.argv[1:3])
data={}
data['parity_only'],eo=snapshot(old)
data['parity_and_elapsed'],en=snapshot(new)
data.update(edge_timestamps_equal=eo==en,
            pcm_equal=data['parity_only']['pcm_sha256']==data['parity_and_elapsed']['pcm_sha256'],
            per_bank_write_coverage=False, release_gate_pass=False)
print(json.dumps(data,indent=2,sort_keys=True))
