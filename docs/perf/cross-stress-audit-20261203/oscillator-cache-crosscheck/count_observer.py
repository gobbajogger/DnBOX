#!/usr/bin/env python3
"""Summarize minimal observer markers, requiring the exact expected callback."""
import collections,json,sys
totals=[collections.Counter(),collections.Counter()]
owners=[set(),set()]
voices=[set(),set()]
for l in sys.stdin:
    if l.startswith('dnbox-balance-invalid,'):raise AssertionError(l.rstrip())
    if not l.startswith('dnbox-balance-admit,'):continue
    _,c,r,own,v=l.rstrip().split(',')
    c,r=int(c),int(r); assert c in (0,1) and 0<=r<=15
    totals[c][r]+=1; owners[c].add(own); voices[c].add(v)
out=[]
for c in (0,1):
    t=sum(totals[c].values())
    assert t==3072,(c,t,totals[c])
    out.append(dict(core=c,total=t,admitted=totals[c][0],fraction=totals[c][0]/t,
                    exclusive_reasons=dict(sorted(totals[c].items())),
                    owner_addresses=sorted(owners[c]),voice_addresses=sorted(voices[c])))
print(json.dumps(out,indent=2))
