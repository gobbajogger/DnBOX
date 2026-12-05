"""Pin a 12-voice hold with individually identifiable real key-up/retrigger transitions."""
import argparse
import ast
import json
from collections import defaultdict
from pathlib import Path
from sys import stdin

CLOCK_TICKS_PER_MS = 2_880_000
ROOTS = (48, 52, 55, 59, 62, 65)
SLOTS = (0x01c61e88, 0x01c63368)
EDGES = ((0, 48, 5650, 5746), (1, 52, 6250, 6346),
         (0, 65, 6900, 6996), (1, 59, 7350, 7446))
BPM_KEY = "3550:SEQ PLAY,3600:SEQ PLAY^"
WATCH = ((0x01c3b8f4,4),) + tuple((p+i*184+o,1)
         for p in SLOTS for i in range(6) for o in (940,941))

def fixtures():
    events=[]
    for lane in range(2):
        events.extend((4400+3*i,0x91+lane,p,88) for i,p in enumerate(ROOTS))
    for lane,p,off,on in EDGES:
        events.extend(((off,0x81+lane,p,0),(on,0x91+lane,p,88)))
    return dict(keys=BPM_KEY, midi=";".join(f"{t}:{s:02x}{p:02x}{v:02x}"
                for t,s,p,v in sorted(events)),
                watch=",".join(f"{a:08x}:{sz}" for a,sz in WATCH))

def snapshots(lines):
    for line in lines:
        if not line.startswith("dnbox-stage "):
            continue
        _,tick,addr,_,raw = line.split(maxsplit=4)
        if int(addr,16)!=WATCH[0][0]:
            continue
        v=ast.literal_eval(raw)
        if len(v)!=len(WATCH):
            raise ValueError("wrong stage-word geometry")
        if v[0] != 0:
            continue
        yield int(tick), [dict(zip(v[1+12*i:13+12*i:2], v[2+12*i:13+12*i:2]))
                          for i in range(2)]

def verify(rows):
    seen=defaultdict(set)
    windows=((4550,5500),(7600,8400))
    for tick, lanes in rows:
        ms=tick / CLOCK_TICKS_PER_MS
        held = lambda lane: all(lane.get(p)==1 for p in ROOTS)
        for i,(begin,end) in enumerate(windows):
            if begin<=ms<end and all(held(l) for l in lanes):
                seen["hold",i].add(tick)
        for i,(lane,root,off,on) in enumerate(EDGES):
            own=lanes[lane]
            other=held(lanes[1-lane])
            if off<=ms<on and own.get(root)==2 and other:
                seen["release",i].add(tick)
            if on<=ms<on+85 and held(own) and other:
                seen["retrigger",i].add(tick)
    if any(len(seen["hold",i])<10 for i in range(len(windows))):
        raise ValueError("missing sustained twelve-voice snapshots")
    if any(not seen[k,i] for i in range(len(EDGES)) for k in ("release","retrigger")):
        raise ValueError("missing native release or retrigger")
    return {"sustained_12_voice_stage_snapshots":[len(seen["hold",i]) for i in range(len(windows))],
            "voice_stage_transitions":[{"lane":lane,"root":root,"off_requested_ms":off,"on_requested_ms":on,
                **{k+"_first_witness_tick":min(seen[k,i]) for k in ("release","retrigger")}}
                for i,(lane,root,off,on) in enumerate(EDGES)]}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("fixture","witness"))
    args=p.parse_args()
    print(json.dumps(fixtures() if args.action=="fixture" else verify(snapshots(stdin)),indent=2))
