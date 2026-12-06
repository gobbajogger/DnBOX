#!/usr/bin/env python3
"""Reconcile disjoint native function spans against a measured parent budget."""
import argparse
from collections import Counter
import json
from pathlib import Path


def score(lines, manifest):
    lo, hi = (manifest[k] for k in ("start_tick", "end_tick"))
    budget=manifest["peer_service_ticks"]
    core=manifest.get("scope_core", 1)
    watch={int(k,16): v for k,v in manifest["watch"].items()}
    if not(lo < hi and budget >= 0 and core == 1 and watch and
           len(watch)==len(manifest["watch"])==len(set(watch.values()))):
        raise ValueError("invalid window, core, budget or duplicate watch")
    entries, observed = Counter(), Counter()
    out={k:dict(calls=0,service_ticks=0,xip_ticks=0) for k in watch.values()}
    active_until=lo
    for line in lines:
        fields=line.split()
        if not fields:
            continue
        if fields[0]=="span-overlap":
            c, _, time = int(fields[1]), int(fields[2],16), int(fields[3])
            if c==core and lo<=time<hi:
                raise ValueError("observer reported overlapping scopes")
        elif fields[0]=="pc":
            t, c, pc = int(fields[1]), int(fields[2]), int(fields[3],16)
            if c==core and pc in watch and lo<=t<hi:
                entries[(pc,t)]+=1
        elif fields[0]=="span":
            c,pc=int(fields[1]),int(fields[2],16)
            a,b,svc,xip,closed=map(int, fields[3:8])
            if c!=core or not lo<=a<hi:
                continue
            if pc not in watch or not (lo<=a<=b<=hi and svc>0 and 0<=xip<=svc and closed==1):
                raise ValueError("invalid or partial measured scope")
            if active_until>a:
                raise ValueError("overlapping measured scopes")
            active_until=b
            item=out[watch[pc]]
            observed[(pc,a)]+=1
            item["calls"]+=1
            item["service_ticks"]+=svc
            item["xip_ticks"]+=xip
    if not entries and not observed:
        raise ValueError("no observed scopes inside measured window")
    if entries!=observed:
        raise ValueError("scope starts do not match completed spans")
    rest=budget-sum(v["service_ticks"] for v in out.values())
    if rest<0:
        raise ValueError("measured scopes exceed parent service budget")
    return dict(scope_core=core,window_start_tick=lo,window_end_tick=hi,
                peer_service_ticks=budget,scopes=out,unattributed_ticks=rest,
                zero_call_scopes=sorted(k for k,v in out.items() if v["calls"]==0))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('log',type=Path)
    p.add_argument('manifest',type=Path)
    a=p.parse_args()
    with a.log.open() as f:
        print(json.dumps(score(f,json.loads(a.manifest.read_text())),indent=2,sort_keys=True))
