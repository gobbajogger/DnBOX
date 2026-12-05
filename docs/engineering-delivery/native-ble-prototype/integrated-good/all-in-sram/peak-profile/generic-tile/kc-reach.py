#!/usr/bin/env python3
"""Measure peak tile ceilings, not runtime admission, from passive voice entry rows."""
import collections,json,sys
from pathlib import Path
p=Path(sys.argv[1])
out={}
for order in ('867-900','900-867'):
    a=collections.defaultdict(list)
    for line in (p/('operands-'+order)/'run.log').open():
        if line.startswith('dnbox-voice-env,'):
            _,tick,c,part,slot,fold,stage,kc,gate,_,tail=line.strip().split(',',10)
            amp,flt=json.loads('['+tail+']')
            a[int(c)].append((int(slot),part,int(kc),(int(stage),int(fold),gate,amp[3],flt[3])))
    q={}
    for c,v in sorted(a.items()):
        assert len(v)==3072 and len(set(t[1] for t in v))==1
        g=[v[i:i+6] for i in range(0,len(v),6)]
        assert all([x[0] for x in t]==list(range(6)) for t in g)
        def coverage(x,k):
            # Leave one subsequent seen entry to observe that state did not transition.
            i=count=groups=0
            while i+k<len(x):
                if all(t[2]>1 and t[3]==x[i][3] for t in x[i:i+k]) and x[i+k][3]==x[i][3]:
                    groups+=1;count+=k;i+=k
                else:i+=1
            return {'groups':groups,'covered_frames':count}
        # Collapse all six lanes for a universal window, e.g. any control tick vetoes.
        whole=[(None,None,min(x[2] for x in f),tuple(x[3] for x in f)) for f in g]
        q[c]={'entry_kc_one':sum(x[2]==1 for x in v),'unique_kc_vectors':len(set(tuple(t[2] for t in f) for f in g)),
              'whole':{k:coverage(whole,k) for k in (4,7,8)},
              'per_voice':{k:[coverage([f[j] for f in g],k) for j in range(6)] for k in (4,7,8)}}
    out[order]=q
assert set(out)=={'867-900','900-867'} and all(set(e)=={0,1} for e in out.values())
print(json.dumps(out,indent=2))
