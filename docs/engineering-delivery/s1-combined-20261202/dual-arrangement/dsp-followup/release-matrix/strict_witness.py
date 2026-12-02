"""Check exact SMK-37 nightly-direct cadence before independent DMA scoring."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

CLOCK=2_880_000_000
PERIOD=512*544*(CLOCK//24_000_000)
HALF_BYTES=512*2*2

def strict_geometry(rows,n_pcm,duration_ms):
    if not rows or rows[0].get("event")!="dma_witness":
        raise ValueError("missing DMA header")
    h=rows[0]
    if (h.get("schema"),h.get("hz"),h.get("cycle_ticks"),h.get("bank_bytes"))!=(1,CLOCK,8,4096):
        raise ValueError("unsupported direct profile")
    epochs=[x for x in rows if x.get("event")=="dma_epoch"]
    if len(epochs)!=1 or rows[1]!=epochs[0] or epochs[0].get("reason")!="arm":
        raise ValueError("expected exactly one initial arm")
    edges=[x for x in rows if x.get("event")=="dma_edge"]
    last=rows[-1]
    if last.get("event")!="dma_end" or 1000*last.get("tick",-1)<duration_ms*CLOCK:
        raise ValueError("truncated witness")
    if type(duration_ms) is not int or duration_ms<=0:
        raise ValueError("invalid witness duration")
    arm=epochs[0]["tick"]
    expected_next=arm+(len(edges)+1)*PERIOD
    if last.get("next_scheduled_tick")!=expected_next or last["tick"]>=expected_next:
        raise ValueError("footer does not end before the next physical flip")
    for i,e in enumerate(edges,1):
        if e.get("seq")!=i or e.get("scheduled_tick")!=arm+i*PERIOD:
            raise ValueError(f"incorrect physical cadence at edge {i}")
    if not edges or n_pcm<=0 or n_pcm%HALF_BYTES:
        raise ValueError("missing or partial PCM half")
    return n_pcm//HALF_BYTES

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("dma",type=Path); p.add_argument("pcm",type=Path)
    p.add_argument("address",type=lambda x:int(x,0)); p.add_argument("duration_ms",type=int)
    p.add_argument("--scorer",type=Path,required=True)
    a=p.parse_args()
    raw=a.dma.read_bytes(); pcm=a.pcm.read_bytes()
    count=strict_geometry([json.loads(l) for l in raw.splitlines()],len(pcm),a.duration_ms)
    spec=importlib.util.spec_from_file_location("dma_score",a.scorer)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    score=module.score_dma_trace(a.dma,a.address,count)
    print(json.dumps(dict(score,witness_clock_hz=CLOCK,
        witness_end_tick=json.loads(raw.splitlines()[-1])["tick"],
        raw_dma_sha256=hashlib.sha256(raw).hexdigest(),
        raw_pcm_sha256=hashlib.sha256(pcm).hexdigest()),sort_keys=True))

if __name__=="__main__":
    main()
