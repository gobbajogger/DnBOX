#!/usr/bin/env python3
"""Bounds for strictly comparable #655/#460 logical stretches."""
import argparse
import json
from pathlib import Path

PINS={
    "elite":"b425f96eaac59b45a0de213bc6500e930f888eb79b15ab60afc51d89bd172342",
    "pro":"a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a",
}


def assess(r):
    if r.get("anchor_complete") is not True or not r["ack"]:
        raise ValueError("missing native anchors")
    slots=[[],[]]
    a,b=r["a"],r["b"]
    for x in (a,b):
        if x["core"] not in (0,1) or not x["ready"] or not x["end"]:
            raise ValueError("missing per-core bounded entry/exit")
        ul,uh=x["ready"]
        vl,vh=x["end"]
        if ul>uh or vl>vh or vh<ul:
            raise ValueError("impossible actor ordering")
        slots[x["core"]].append(x)
    work=[[0,0],[0,0]]
    for core in range(2):
        s=sorted(slots[core],key=lambda x:x["ready"][0])
        if len(s)==2 and s[0]["end"][1]>s[1]["ready"][0]:
            raise ValueError("same-core spans not proven disjoint")
        for x in s:
            work[core][0]+=max(0,x["end"][0]-x["ready"][1])
            work[core][1]+=max(0,x["end"][1]-x["ready"][0])
    a,b=r["a"],r["b"]
    overlap=[0,0] if a["core"]==b["core"] else [
        max(0,min(a["end"][0], b["end"][0])-max(a["ready"][1], b["ready"][1])),
        max(0,min(a["end"][1], b["end"][1])-max(a["ready"][0], b["ready"][0]))]
    marks=r["stages"]
    if len(marks)!=5:
        raise ValueError("missing engine-stage observations")
    marks=[x if isinstance(x,list) else [x,x] for x in marks]
    if any(lo>hi for lo,hi in marks) or any(x[0]>y[1] for x,y in zip(marks,marks[1:])):
        raise ValueError("inconsistent engine-stage order")
    coupled=[max(0,marks[4][0]-marks[2][1]),max(0,marks[4][1]-marks[2][0])]
    return dict(workload_by_core=work,parallel_synth_work=[max(x[i] for x in work) for i in range(2)],
                simultaneous_synth=overlap,post808_to_mixB=coupled,
                oncore_attribution=[[a["core"],a["end"][0],a["end"][1]],
                                    [b["core"],b["end"][0],b["end"][1]]])


def paired(fe, rev):
    def entries(rows):
        found={}
        for r in rows:
            if r.get("clean_progress") is not True or r["n"]<=0 or r["n"]>256:
                continue
            # Exact sequence sample clock, process extent, published playhead
            # and native root/stage slots, excluding discontinuity ambiguity.
            k=(r["logical"],r["n"],tuple(r["steps"]),tuple(map(tuple,r["voices"])))
            if k in found:
                raise ValueError("duplicate logical span key")
            found[k]=r
        return found
    a,b=entries(fe),entries(rev)
    return [dict(logical=k[0],n=k[1],forward=assess(a[k]),reverse=assess(b[k]),
                 xruns_during=[a[k]["xruns_during"],b[k]["xruns_during"]])
            for k in sorted(a.keys()&b.keys())]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("forward",type=Path); p.add_argument("reverse",type=Path)
    args=p.parse_args()
    a,b=(json.loads(getattr(args,k).read_text()) for k in ("forward","reverse"))
    if a["board"]!=b["board"] or a["elf"]!=PINS[a["board"]] or a["elf"]!=b["elf"]:
        p.error("not the pinned same-image board")
    for doc,programs in ((a,[655,460]),(b,[460,655])):
        if doc["programs"]!=programs or doc["phase_ms"]!=0 or doc.get("raw_hashes_match") is not True:
            p.error("wrong order/phase or unverified observer parity")
    result=paired(a["rows"],b["rows"])
    if not result:
        p.error("no fully comparable windows")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
