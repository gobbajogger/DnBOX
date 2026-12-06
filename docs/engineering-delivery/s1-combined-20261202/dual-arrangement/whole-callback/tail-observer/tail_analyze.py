#!/usr/bin/env python3
"""Strict compact callback store attribution; no modeling of unknown stores."""
from dataclasses import dataclass
import argparse
import gzip
import hashlib
import sys
import json
from pathlib import Path


@dataclass
class StoreGroup:
    bank:int
    chunk:int
    free_edge:int
    active_edge:int
    free_count:int
    free_first:int
    active_first:int
    active_last:int
    active_count:int
    free_last:int=0


def close_callback(groups,bank,edge,deadline,spans=()):
    if not groups or any(g.bank!=bank for g in groups):
        raise ValueError("callback has unknown or mixed owner bank")
    if len({g.chunk for g in groups})!=len(groups):
        raise ValueError("duplicate PCM chunk")
    for g in groups:
        if g.active_count and (g.active_edge!=edge or not deadline<=g.active_first<=g.active_last):
            raise ValueError("active-bank store phase does not match target physical edge")
        if g.free_count and (g.free_edge!=edge-1 or not g.free_first<=g.free_last<deadline):
            raise ValueError("free-bank store phase does not match target physical edge")
    durations=[[0,0],[0,0]]
    latest=[None,None]
    for _,core,(ul,uh),(vl,vh) in sorted(spans,key=lambda s:(s[1],s[2][0])):
        # Non-overlap on one actor is necessary before adding work. Parallel
        # C0 and C1 are represented separately, never summed together.
        if latest[core] is not None and uh<latest[core] or ul>uh or vl>vh or vh<ul:
            raise ValueError("ambiguous or contradictory same-core chronology")
        latest[core]=vl
        durations[core][0]+=max(0,vl-uh)
        durations[core][1]+=max(0,vh-ul)
    return dict(last_active=max((g.active_last for g in groups if g.active_count),default=None),
                last_free=max((g.free_last for g in groups if g.free_count),default=None),
                active_count=sum(g.active_count for g in groups),
                parallel_tail_ticks=tuple(max(x[i] for x in durations) for i in range(2)),
                work_by_core=durations)


def parse_raw(capture):
    active=None
    output={}
    pcs={
        "0200d846":("FX",True),"0200da54":("FX",False),
        "02004b8c":("master",True),"0200506c":("master",False),
        "0200cb68":("convert",True),"0200cc48":("convert",False),
    }
    log=capture/"run.log.gz"
    with (gzip.open(log,"rt") if log.exists() else (capture/"run.log").open()) as file:
        for l in file:
            if not l.startswith("dnbox-tail-"): continue
            p=l.rstrip().split(",")
            kind=p[0]
            if kind=="dnbox-tail-open":
                tick,half=map(int,p[1:])
                if active is not None:
                    raise ValueError("callback trace has no close")
                active=dict(half=half,opening=tick,spans=[],groups=[],stack={},convert=[])
            elif kind=="dnbox-tail-fn" and active:
                tick,half,core,lo,hi=map(int,p[1:6])
                label,enter=pcs[p[6]]
                ptr,n=int(p[7],16),int(p[8])
                if half!=active["half"]: raise ValueError("function crossed callback ownership")
                bracket=(tick+lo,tick+hi) if core else (tick,tick)
                key=core,label
                if enter:
                    if key in active["stack"] or not 1<=n<=256:
                        raise ValueError("nested or invalid tail span")
                    active["stack"][key]=(bracket,ptr,n)
                elif key not in active["stack"]:
                    raise ValueError("native function return without entry")
                else:
                    start,ptr,n=active["stack"].pop(key)
                    active["spans"].append((label,core,start,bracket))
                    if label=="convert":
                        active["convert"].append((core,ptr,n,start,bracket))
            elif kind=="dnbox-tail-close":
                tick,half,ok=map(int,p[1:])
                if not active or active["half"]!=half or active["stack"] or ok!=1:
                    raise ValueError("bad callback close/ownership")
                active["closing"]=tick
                output[half]=active
                active=None
            elif kind=="dnbox-tail-stores":
                half,bank,chunk,fe,fc,ff,fl,ae,ac,af,al=map(int,p[1:])
                output[half]["groups"].append(StoreGroup(bank,chunk,fe,ae,fc,ff,af,al,ac,fl))
    if active is not None:
        raise ValueError("unterminated callback")
    return output


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture",type=Path)
    p.add_argument("exact_reverse_baseline",type=Path)
    p.add_argument("pro_elf",type=Path)
    p.add_argument("matched_readback",type=Path)
    a=p.parse_args()
    pins=Path(__file__).resolve().parent.parent/"unlike-paired/baseline-pins.json"
    fixed=json.loads(pins.read_text())["pro/reverse"]
    if digest(a.pro_elf)!="a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a":
        p.error("wrong Pro guest ELF pinned to these observer addresses")
    if any(digest(a.capture/f)!=h or digest(a.exact_reverse_baseline/f)!=h for f,h in fixed.items()):
        p.error("observer differs from exact original PCM/DMA/NOR/RAM hashes")
    timeline={e["seq"]:e for l in (a.capture/"dma.jsonl").open()
              if (e:=json.loads(l)).get("event")=="dma_edge"}
    raw=parse_raw(a.capture)
    qualifying=[x for x in json.loads(a.matched_readback.read_text())["460-655"]
                if x["actual_failed"] and x["dma_edge_failed"] and x["stable"]
                and x["B_publish_vs_deadline_us"][0]<=0]
    out=[]
    rejected=[]
    for r in qualifying:
        half,edge=r["half"],r["deadline_edge"]
        try:
            seen=raw[half]
            nxt=timeline[edge]
            if len(seen["convert"])!=2 or any(c[0]!=0 or c[2]!=256 for c in seen["convert"]):
                raise ValueError("expected two exact 256-frame C0 conversion owners")
            base=0x01c484bc+nxt["active_half"]*4096
            if {c[1] for c in seen["convert"]}!={base,base+2048}:
                raise ValueError("conversion pointer disagrees with independent DMA bank")
            closure=close_callback(seen["groups"],bank=nxt["active_half"],edge=edge,
                             deadline=nxt["scheduled_tick"],spans=seen["spans"])
            if len(seen["groups"])!=2 or not all(
                    g.free_count+g.active_count>=512 for g in seen["groups"]):
                raise ValueError("missing PCM stores in either conversion chunk")
            out.append(dict(half=half, deadline_edge=edge, deadline_tick=nxt["scheduled_tick"],
                            B_publish_vs_deadline_us=r["B_publish_vs_deadline_us"],
                            function_spans=seen["spans"],convert=seen["convert"],**closure))
        except (KeyError,ValueError) as e:
            rejected.append(dict(half=half,edge=edge,reason=str(e)))
    if not out:
        p.error("no attribution windows with complete ownership and markers")
    print(json.dumps(dict(qualified=out,rejected=rejected),indent=2))


if __name__=="__main__":
    main()
