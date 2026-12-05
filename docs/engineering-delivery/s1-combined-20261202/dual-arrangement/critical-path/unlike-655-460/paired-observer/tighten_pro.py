#!/usr/bin/env python3
"""Independent post-callback XRUN attribution from already saved Pro archives."""
import ast
import bisect
import gzip
import json
import sys
from pathlib import Path
from raw_to_rows import FIELDS, ROOTS, sha

CLK=2880
BASE=Path("/workspace/scratch/3a7051e761a0/dnbox-655-460-baseline-owner")
VOICE_ADDR={addr for name,(addr,_) in FIELDS.items() if "_root_" in name or "_stage_" in name}


def parse(capture):
    active=None
    finished=None
    out=[]
    span=None
    with gzip.open(capture/"run.log.gz","rt") as f:
        for line in f:
            if line.startswith("dnbox-stage "):
                _,tick,addr,_,raw=line.split(maxsplit=4)
                tick,addr=int(tick),int(addr,16)
                if not 12_672_000_000<=tick<24_480_000_000:
                    continue
                vals=ast.literal_eval(raw)
                assert len(vals)==len(FIELDS)
                q=dict(zip(FIELDS,vals))
                if addr==FIELDS["in_audio"][0]:
                    if q["in_audio"]==1:
                        assert active is None
                        finished=None
                        active=dict(half=q["half"],open=tick,xruns_at_open=q["xruns"],spans=[])
                    elif active:
                        assert q["half"]==active["half"]+1
                        active["close"]=tick
                        out.append(active)
                        finished,active,span=active,None,None
                elif addr==FIELDS["xruns"][0] and active is None and finished:
                    assert q["xruns"]==finished["xruns_at_open"]+1
                    finished["xrun_after_close"]=tick
                elif addr==FIELDS["stage"][0] and active:
                    stage=q["stage"]
                    if stage==0:
                        span=dict(flags=q,stage={0:(tick,q)},renders={},reads={},submit={},ack={},order=[],stable=True)
                        active["spans"].append(span)
                    elif span and stage in (1,2,3,4):
                        assert stage not in span["stage"]
                        span["stage"][stage]=(tick,q)
                        span["order"].append(f"S{stage}")
                elif addr in VOICE_ADDR and span:
                    span["stable"]=False
            elif line.startswith("dnbox-room2,") and span:
                p=line.rstrip().split(",")
                tick,core,lo,hi=map(int,p[1:5])
                pc,half,job,done,bad=p[5],*map(int,p[6:10])
                mark=(tick+lo,tick+hi) if core else (tick,tick)
                if pc=="0200a0fa":
                    span["submit"][job]=mark
                elif pc=="01c00f9e" and not bad and job==done:
                    span["ack"][job]=mark
                    span["order"].append(f"ACK{job}")
                elif pc=="0200a240":
                    owner=int(p[12],16)
                    if owner in ROOTS:
                        assert core not in span["renders"]
                        span["renders"][core]=dict(lane=ROOTS.index(owner),entry=mark,n=int(p[16]))
                elif pc=="0200b98c" and core in span["renders"]:
                    span["renders"][core]["exit"]=mark
                    span["order"].append(f"E{core}")
                elif pc in ("02020162","0202016c","0200d2b6","0200d2c8"):
                    if int(p[17],16) in (0x01c75200,0x01c75600,0x01c75a00,0x01c75e00):
                        span["reads"].setdefault(core,mark)
                        span["order"].append(f"R{core}")
    return out


def tighten(cb,s,deadline,edge):
    r=s["renders"]
    if set(r)!={0,1} or r[0]["lane"]!=0 or r[1]["lane"]!=1 or "exit" not in r[0] or "exit" not in r[1]:
        return
    st=s["stage"]
    if set(st)!={0,1,2,3,4} or st[2][1]["core1_mask"]!=10 or st[4][1]["core1_mask"]!=10:
        return
    job=st[4][1]["job"]
    if st[4][1]["done"]==job or job not in s["submit"] or job not in s["ack"] or set(s["reads"])!={0,1}:
        return
    if st[2][1]["job"]!=job or st[2][1]["next"]!=1 or st[4][1]["next"]!=3:
        return
    o=s["order"]
    if not o.index("E1")<o.index("R1")<o.index("S4")<o.index(f"ACK{job}"):
        return
    stage2=(max(st[0][0],s["submit"][job][0]),min(r[1]["entry"][1],s["reads"][0][1]))
    stage3=st[3][0] # proven C0: lane A on C0 and not assigned to the peer
    stage4=(max(stage3,s["reads"][1][0],r[1]["exit"][0]),s["ack"][job][1])
    if stage2[0]>stage2[1] or stage4[0]>stage4[1]:
        return
    ae=r[0]["exit"][0]
    bl,bh=r[1]["exit"]
    conv=lambda v:round(v/CLK,3)
    d=lambda pair:[conv(v-deadline) for v in pair]
    return dict(half=cb["half"],deadline_edge=edge,
                actual_failed="xrun_after_close" in cb,stable=s["stable"],
                logical=st[0][1]["seq_ext_now"],n=r[1]["n"],
                wait808_us=[conv(max(0,stage2[0]-ae)),conv(max(0,stage2[1]-ae))],
                waitB_afterA_us=[conv(max(0,stage3-bh)),conv(max(0,stage3-bl))],
                B_return_vs_deadline_us=d((bl,bh)), B_publish_vs_deadline_us=d(stage4),
                B_gap_after_A_publish_us=[conv(bl-stage3),conv(bh-stage3)],
                tail_close_vs_deadline_us=conv(cb["close"]-deadline))


def run(order):
    d=BASE/f"clean-baseline-pro-p{order}-directpair"
    orig=d/"crossprofile-0-8500"
    cap=d/"paired-observer-v2-0-8500"
    for f in ("dac.s16le","dma.jsonl","flash.bin","ram.bin"):
        assert sha(orig/f)==sha(cap/f)
    sys.path.insert(0,"/tmp/dnperf/src/docs/engineering-delivery/synth-one-realtime-handoff/fixture")
    from dma_score import score_dma_trace
    bad=set(score_dma_trace(cap/"dma.jsonl",0x1c484bc,671,include_failed_edges=True)["failed_edges"])
    dmas=[e for l in (cap/"dma.jsonl").open() if (e:=json.loads(l)).get("event")=="dma_edge"]
    ts=[e["observed_tick"] for e in dmas]
    out=[]
    for cb in parse(cap):
        i=bisect.bisect_right(ts,cb["open"])-1
        # Disallow an ambiguous delayed start around bank selection. Conservative
        # 80 us admission and only classify the actual subsequent physical flip.
        if not 0<=i<len(ts)-1 or cb["open"]-ts[i]>80*CLK or not cb["spans"]:
            continue
        edge=dmas[i+1]["seq"]
        x=tighten(cb,cb["spans"][-1],dmas[i+1]["scheduled_tick"],edge)
        if x:
            x["dma_edge_failed"]=edge in bad
            out.append(x)
    return out


if __name__=="__main__":
    print(json.dumps({k:run(k) for k in ("655-460","460-655")},indent=2))
