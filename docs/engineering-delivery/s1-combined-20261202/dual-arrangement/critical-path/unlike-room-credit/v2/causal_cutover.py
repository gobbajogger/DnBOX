#!/usr/bin/env python3
"""Measured C0 wait geometry meets strictly ordered C1 Room work.

Credit is conditional on the destination being no slower than the source's
observed upper execution bound, and transfer fitting the selected per-tile
budget. No positive conditional credit is a measured wall-speedup.
"""
import argparse
import json
from pathlib import Path
from normalize_capture import normalize, parse

TICKS_US = 2880


def bounds(e):
    return (e["tick"]+e["offset"][0],e["tick"]+e["offset"][1])


def causal_bounds(events):
    """Intersect time brackets with exact same-core instruction order."""
    out = {}
    for core in (0,1):
        stream = sorted((e for e in events.values() if e["core"] == core),
                        key=lambda e:e["observed_order"])
        lo_prev = 0
        for e in stream:
            lo,hi = bounds(e)
            lo_prev=max(lo_prev,lo)
            out[e["observed_order"]]=[lo_prev,hi]
        hi_next = float("inf")
        for e in reversed(stream):
            lo,hi=out[e["observed_order"]]
            hi_next=min(hi_next,hi)
            if hi_next<lo:
                raise ValueError("same-core chronology contradicts clock brackets")
            out[e["observed_order"]][1]=hi_next
    return out


def union_us(intervals):
    frontier = 0
    total = 0
    for lo,hi in sorted(intervals):
        if hi > lo:
            total += max(0,hi-max(lo,frontier))
            frontier=max(frontier,hi)
    return total


def evaluate(cb, transfer):
    if not cb["markers_complete"] or cb["critical_core"]!=1:
        raise ValueError("no complete C1-room to C0-wait lane; BLE peer not assumed idle")
    tiles=cb["tiles"]
    expected={}
    events={}
    for t in tiles:
        if t["first"] != expected.get(t["span"],0):
            raise ValueError("Room inventory gap or overlap")
        expected[t["span"]]=t["first"]+t["count"]
        for kind in ("ready","end","return","consumer"):
            e=t[kind]
            events[e["observed_order"]]=e
    if expected!={int(k):v for k,v in cb["span_lengths"].items()}:
        raise ValueError("Room inventory excludes recorded span frames")
    for w in cb["peer_windows"]:
        for e in (w["ack"],w["wait_start"],w["wait_success"]):
            events[e["observed_order"]]=e
    bt=causal_bounds(events)
    def bt_of(e): return bt[e["observed_order"]]
    windows=[]
    for w in cb["peer_windows"]:
        ack, start, end=(w[k] for k in ("ack","wait_start","wait_success"))
        if ack["core"]!=1 or start["core"]!=0 or end["core"]!=0 or ack["bad"] \
            or ack["job"] != ack["done"] or len({ack["job"],start["job"],end["job"]})!=1:
            raise ValueError("mailbox wait ownership is not proven")
        lo_start,hi_start=bt_of(start)
        lo_ack,hi_ack=bt_of(ack)
        lo_end,hi_end=bt_of(end)
        windows.append((lo_start,hi_start,min(lo_ack,lo_end),min(hi_ack,hi_end)))
    windows.sort()
    if any(a[3]>b[0] for a,b in zip(windows,windows[1:])):
        raise ValueError("possibly overlapping C0 waits")
    cursor=0
    lower=0
    used=0
    upper_work=0
    optimistic=[]
    for t in tiles:
        r,e,j,k=(t[n] for n in ("ready","end","return","consumer"))
        if not r["observed_order"]<e["observed_order"]<j["observed_order"]<k["observed_order"]:
            raise ValueError("out-of-order Room closure")
        rl,rh=bt_of(r)
        el,eh=bt_of(e)
        jl,jh=bt_of(j)
        kl,kh=bt_of(k)
        lo_work=max(0,el-rh)
        hi_work=max(0,eh-rl)
        # Any valid ownership shift must finish by the earlier original
        # join/consumer. Use optimistic endpoints for a separate upper bound.
        eligible=False
        for ws,_,_,we in windows:
            lo,hi=max(ws,rl),min(we,jh,kh)
            if hi>lo:
                optimistic.append((lo,hi))
                if hi-lo>=lo_work+transfer:
                    eligible=True
        if eligible:
            upper_work+=max(0,hi_work-transfer)
        for _,ws,we,_ in windows:
            start=max(ws,rh,cursor)
            finish=start+hi_work+transfer
            if finish<=min(we,jl,kl):
                # Debit any scheduling past earliest baseline tile end. The
                # caller must still treat net speedup as unproven.
                gain=max(0,lo_work-transfer-max(0,finish-el))
                if gain:
                    lower+=gain
                    cursor=finish
                    used+=1
                    break
    return dict(lower_ticks=lower,upper_ticks=min(union_us(optimistic),upper_work),tiles_credited=used)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("--transfer-us",nargs="+",type=int,default=[0,1,3,5,8])
    args=p.parse_args()
    rows=sorted(normalize(parse(args.archive),1), key=lambda r:r["end"]-r["start"],reverse=True)[:21]
    if len(rows)!=21: raise ValueError("not enough fully ranked callbacks")
    out={"label":"conditional bounds only; unknown transfer and no measured speedup",
         "destination":"C0 matching mailbox waits only; C1 BLE poll is not proven idle", "rows":[]}
    for t in args.transfer_us:
        if t<0: raise ValueError("negative transfer")
        out["rows"].append(dict(transfer_us=t,callbacks=[
            dict(edge=r["edge"],callback_us=(r["end"]-r["start"])/TICKS_US,
                 **evaluate(r,t*TICKS_US)) for r in rows]))
    print(json.dumps(out,indent=2))


if __name__=="__main__":
    main()
