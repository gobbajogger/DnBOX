#!/usr/bin/env python3
"""Read only complete six-entry serial cohorts; never pair entries across lanes or frames."""
from collections import defaultdict, Counter
from pathlib import Path
import hashlib,json,re,sys
d=Path(__file__).parent
def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
o=sys.argv[1]
p=d/('operands-'+o)
r=json.loads((d/('report-'+o+'.json')).read_text())
assert all(sha(p/k)==v for k,v in r['all_hashes'].items()),'operand observer changed runtime/witness'
log=(p/'run.log').read_text()
base=(d/('stage-'+o)/'run.log').read_text()
assert [l for l in log.splitlines() if 'usb out:' in l]==[l for l in base.splitlines() if 'usb out:' in l]
assert 'dnbox-voice-invalid,' not in log
rows=defaultdict(list)
for l in log.splitlines():
    if not l.startswith('dnbox-voice-env,'):continue
    a=re.fullmatch(r'dnbox-voice-env,(\d+),([01]),([0-9a-f]{8}),(\d+),(\d+),(\d+),(-?\d+),([0-9a-f]{8}),([0-9a-f]{8}),(\[.+?\]),(\[.+?\])',l)
    assert a,l
    t,c,pointer,j,fold,stage,kc,gate,amp_mirror,amp,filt=a.groups()
    t,c,j,fold,stage,kc=map(int,(t,c,j,fold,stage,kc))
    assert r['peak']['lo']<=t<r['peak']['hi']
    amp=tuple(json.loads(amp)); filt=tuple(json.loads(filt))
    assert len(amp)==len(filt)==5
    rows[c].append(dict(j=j,t=t,part=pointer,fold=fold,stage=stage,kc=kc,gate=gate,amp=amp,filt=filt))
out={}
for c in (0,1):
    a=rows[c]
    assert len(a)==r['voice_entry_count'][c]['voice_run_generic']==3072
    assert len({x['part'] for x in a})==1 and all(a[i-1]['t']<=a[i]['t'] for i in range(1,len(a)))
    pairs=[]
    for i in range(0,len(a),6):
        group=a[i:i+6]
        assert [x['j'] for x in group]==list(range(6)), ('not a complete fixed six-slot serial group',o,c,i)
        pairs.append(group)
    counts=Counter(samples=len(a),frame_cohorts=len(pairs))
    for group in pairs:
        seen_a=set();seen_f=set();seen_af=set()
        for v in group:
            counts['folds:'+str(v['fold'])]+=1
            if v['fold']!=3 or v['stage']!=1:continue # exact generic held-fold code only
            k=(v['gate'],v['amp']); m=(v['gate'],v['filt'])
            counts['amplitude_follower']+=k in seen_a
            counts['filter_follower']+=m in seen_f
            counts['both_follower']+=(k,m) in seen_af
            seen_a.add(k);seen_f.add(m);seen_af.add((k,m))
    out[c]=dict(counts)
print(json.dumps(dict(order=o,peak=r['peak']['callback'],lower_bound_exploration=out,comparison=r['all_hashes'],
    scope='matched full serial cohorts; exact generic held-fold input equality, before per-voice stores and dispatch overhead'),indent=2))
