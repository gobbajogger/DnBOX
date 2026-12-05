#!/usr/bin/env python3
"""Zero-handoff optimistic GEOMETRY bound, not a measured speedup."""
import sys
from pathlib import Path
from normalize_capture import normalize, parse


def ep(e, i):
    return e["tick"]+e["offset"][i]


def bound(cb):
    if not cb["markers_complete"]:
        return None
    intervals=[]
    for window in cb["peer_windows"]:
        if cb["critical_core"]==1:
            start=ep(window["wait_start"],0)
            end=min(ep(window["wait_success"],1),ep(window["ack"],1))
        else:
            start=max(ep(window["ack"],0),ep(window["idle"],0))
            end=ep(window["submit"],1)
        for tile in cb["tiles"]:
            lo=max(start,ep(tile["ready"],0))
            hi=min(end,ep(tile["return"],1),ep(tile["consumer"],1))
            if lo<hi:
                intervals.append((lo,hi))
    added=0
    stop=0
    for lo,hi in sorted(intervals):
        added+=max(0,hi-max(lo,stop))
        stop=max(stop,hi)
    return added


if __name__=="__main__":
    rows=sorted(normalize(parse(Path(sys.argv[1])),1),
                key=lambda x:x["end"]-x["start"],reverse=True)
    print("edge,callback_us,critical_core,windows,zero_handoff_upper_us")
    for cb in rows[:21]:
        upper=bound(cb)
        print(cb["edge"],round((cb["end"]-cb["start"])/2880,3),cb["critical_core"],
              len(cb["peer_windows"]),"unscorable" if upper is None else round(upper/2880,3),sep=",")
