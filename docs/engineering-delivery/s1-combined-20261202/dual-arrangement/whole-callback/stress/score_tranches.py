"""Classify broken physical DMA edges in predetermined workload windows."""
import argparse
import json
import sys
from pathlib import Path
from transition import CLOCK_TICKS_PER_MS, EDGES
p=argparse.ArgumentParser()
p.add_argument("trace",type=Path)
p.add_argument("pcm",type=Path)
p.add_argument("abuf",type=lambda n:int(n,0))
p.add_argument("scorer",type=Path)
a=p.parse_args()
sys.path.insert(0,str(a.scorer.parent))
from dma_score import score_dma_trace
assert a.scorer.resolve()==Path(sys.modules["dma_score"].__file__).resolve()
score=score_dma_trace(a.trace,a.abuf,a.pcm.stat().st_size//2048,include_failed_edges=True)
bad=set(score["failed_edges"])
e=[k for s in a.trace.open() if (k:=json.loads(s))["event"]=="dma_edge"]
scored={k["seq"]:k["scheduled_tick"]/CLOCK_TICKS_PER_MS for k in e if k["seq"]>=3}
assert len(scored)==score["dma_scored_halves"] and bad<=scored.keys()
windows=[("sustained_hold",4550,5500),("sustained_restored",7600,8400)]
for i,(_,_,off,on) in enumerate(EDGES):
    windows.extend(((f"release_{i+1}",off,on),(f"retrigger_{i+1}",on,on+85)))
def window(name,begin,end):
    edges={k for k,ms in scored.items() if begin<=ms<end}
    if not edges:
        raise ValueError("No physical edges in "+name)
    return {"window":name,"start_ms":begin,"end_ms":end,"scored":len(edges),
            "independently_failed":len(edges&bad)}
print(json.dumps([window(*w) for w in windows],indent=2))
