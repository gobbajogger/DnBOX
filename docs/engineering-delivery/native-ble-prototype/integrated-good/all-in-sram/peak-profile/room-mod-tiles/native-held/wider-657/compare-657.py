#!/usr/bin/env python3
"""Compare matched held screening runs; absolute edge results require equal arm ticks."""
import hashlib
import json
from pathlib import Path
import sys
from dma_score import score_dma_trace

root=Path(sys.argv[1])
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def get(v,order):
    p=root/f"{v}-{order}"
    r=json.loads((root/f"{v}-{order}.json").read_text())
    log=(p/"run.log").read_text().splitlines()
    midi=[x.split("usb out: ",1)[1] for x in log if "usb out: " in x]
    h,*events,footer=map(json.loads,(p/"dma.jsonl").read_text().splitlines())
    arms=[x for x in events if x["event"]=="dma_epoch"]
    assert len(arms)==1 and arms[0]["reason"]=="arm"
    edges=[x for x in events if x["event"]=="dma_edge"]
    need=33423360*(h["hz"]//2880000000)
    assert len(edges)==687 and all(e["seq"]==i and e["scheduled_tick"]==arms[0]["tick"]+i*need
                                 for i,e in enumerate(edges,1))
    assert footer["tick"]>=h["hz"]*85//10 and footer["next_scheduled_tick"]==arms[0]["tick"]+(len(edges)+1)*need
    s=score_dma_trace(p/"dma.jsonl",h["abuf_address"],(p/"pcm.raw").stat().st_size//2048,include_failed_edges=True)
    bad=s.pop("failed_edges")
    assert s["dma_failed_edge_count"]==r["dma_failed_edge_count"]==len(set(bad))
    assert r["dma_scored_halves"]==s["dma_scored_halves"] and r["pcm_sha256"]==sha(p/"pcm.raw")
    return {"score":r,"arm_tick":arms[0]["tick"],"failed_edges":bad,"midi":midi,
            "stage":(root/f"{v}-{order}.stage").read_text().split()[:6],"trace_sha":sha(p/"dma.jsonl")}
out={}
for order in ("657-900","900-657"):
    a,b=[get(v,order) for v in ("control","candidate")]
    assert a["stage"]==b["stage"] and len(a["midi"])==12 and a["midi"]==b["midi"]
    delta=b["arm_tick"]-a["arm_tick"]
    row={"control":a,"candidate":b,"candidate_minus_control":{k:b["score"][k]-a["score"][k]
             for k in ("peak_us","dma_failed_edge_count","guard","xruns")},"arm_delta_ticks":delta,
             "pcm_equal":a["score"]["pcm_sha256"]==b["score"]["pcm_sha256"]}
    if delta==0:
        row["physical_edges_only"]={"new":sorted(set(b["failed_edges"])-set(a["failed_edges"])),
                                     "recovered":sorted(set(a["failed_edges"])-set(b["failed_edges"]))}
    out[order]=row
print(json.dumps(out,indent=2))

