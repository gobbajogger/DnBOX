#!/usr/bin/env python3
"""Audit observed voice-entry waveform metadata, not accepted changes or savings."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import struct

from op_scope_receipt import ARTIFACTS, digest


def decode(words):
    ks=tuple(int(w,16) for w in words[:2])
    fs=tuple(struct.unpack('<f',int(w,16).to_bytes(4,'little'))[0] for w in words[2:4])
    mode=int(words[4],16)
    flags=tuple('positive' if f>0 else 'nonpositive' if f<=0 else 'unordered' for f in fs)
    return ks,flags,int(bool(mode&2))


def summarize(baseline, observed):
    artifacts={}
    for name in ARTIFACTS:
        x=digest(observed/name)
        if not (observed/name).stat().st_size or x!=digest(baseline/name):
            raise ValueError(f'observer changed {name}')
        artifacts[name]=x
    seen,meta=Counter(),Counter()
    combos=defaultdict(Counter)
    leaves=Counter()
    for l in (observed/'run.log').read_text().splitlines():
        fields=l.split()
        if not fields:
            continue
        if fields[0]=='voice-meta-unknown-state':
            raise ValueError(f'unknown voice pointer: {l}')
        if fields[0]=='pc':
            _,t,c,pc,*_=fields
            # These function PCs are pinned to the selected code image.
            if pc=='02006d3a':
                seen[(int(c), int(t))]+=1
            if pc=='02066a12':
                leaves[c]+=1
        elif fields[0]=='voice-meta':
            _,t,c,lane,*words=fields
            c,t,lane=int(c),int(t),int(lane)
            if c not in (0,1) or lane not in (0,1) or len(words)!=5:
                raise ValueError('malformed voice row')
            ks,flags,bl=decode(words)
            if any(k not in (0,1,2) for k in ks):
                raise ValueError(f'raw metadata is not generic morphology {l}')
            meta[(c,t)]+=1
            for osc,(kind,frac_class) in enumerate(zip(ks,flags)):
                combos[(lane,c,osc)][(kind,frac_class,bl)]+=1
    if not seen or seen!=meta:
        raise ValueError('not all generic entry witnesses had one metadata row')
    out=[]
    for (lane,core,osc), table in sorted(combos.items()):
        v=[dict(kind=k,frac=frac,bl=bool(bl),entries=n) for (k,frac,bl),n in sorted(table.items())]
        n=sum(z['entries'] for z in v)
        out.append(dict(lane='AB'[lane],core=core,oscillator=osc+1,generic_entries=n,
                        tag7_shape_inputs=sum(z['entries'] for z in v if z['kind']==0 and z['frac']=='positive' and z['bl']),observations=v))
    return dict(artifact_parity=artifacts,common_fallback_leaf_entries_by_core=dict(leaves),
                oscillator_input_counts_by_lane_core=out)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('baseline',type=Path);p.add_argument('observed',type=Path)
    a=p.parse_args()
    print(json.dumps(summarize(a.baseline,a.observed),indent=2,sort_keys=True))
