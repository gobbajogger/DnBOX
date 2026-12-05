#!/usr/bin/env python3
"""Check per-span typed preflight equality against both native synth entries."""
from collections import Counter
import argparse
import csv
import json
from pathlib import Path

def score(path: Path):
    preflight={}
    inner={}
    for tag,t,*values in csv.reader(path.open()):
        count=5 if tag=='dnbox-preflight' else 6
        if tag not in ('dnbox-preflight','dnbox-pair-entry') or len(values)!=count:
            raise ValueError(f"Unexpected observation {tag} on {path.name}")
        store=preflight if tag=='dnbox-preflight' else inner
        tick=int(t)
        if tick in store: raise ValueError(f"duplicate {tag} for {tick}")
        store[tick]=tuple(map(int,values))
    if not preflight: raise ValueError("No preflights")
    stats=Counter()
    spans=[]
    for tick,(a,b,s,r,d) in sorted(preflight.items()):
        got=inner.get(tick)
        if any(x not in (0,1) for x in (a,b,s,r,d)):
            raise ValueError("Bad preflight boolean")
        state_equal=bool(a and b and s and r and d)
        stats['preflight_equal']+=state_equal
        stats['preflight_typed']+=bool(a and b)
        for flag,key in ((s,'core_equal'),(r,'room_equal'),(d,'delay_equal')):
            stats[key]+=flag
        if got is None: continue
        ea,eb,fa,fb,valid,equal=got
        if valid not in (0,1) or equal not in (0,1) or equal>valid:
            raise ValueError("Malformed inner observer state")
        matched=bool(valid and ea>0 and eb>0 and fa>0 and fb>0 and fa==fb)
        exact=bool(equal and matched)
        if not matched: stats['inner_invalid']+=1
        stats['inner_typed']+=matched
        stats['inner_equal']+=exact
        stats['equal_at_both']+=state_equal and exact
        stats['preflight_equal_inner_differs']+=state_equal and matched and not exact
        stats['preflight_equal_inner_missing_or_invalid']+=state_equal and not matched
        stats['preflight_differs_inner_equal']+=not state_equal and exact
        spans.append(dict(tick=tick,preflight_equal=state_equal,inner_valid=matched,inner_equal=exact,frames=[fa,fb],entries=[ea,eb]))
    stats['preflights']=len(preflight); stats['inner_observations']=len(inner)
    stats['unpaired_preflight']=len(preflight.keys()-inner.keys());stats['unpaired_inner']=len(inner.keys()-preflight.keys())
    return dict(counts=dict(stats),spans=spans)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("trace",type=Path,nargs='+')
    args=p.parse_args()
    print(json.dumps({path.stem:score(path) for path in args.trace},indent=2))
