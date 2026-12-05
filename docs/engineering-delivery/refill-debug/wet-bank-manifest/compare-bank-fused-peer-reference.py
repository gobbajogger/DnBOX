import json,sys
from pathlib import Path
from bank_load import actual_wet
root=Path(__file__).resolve().parent
def read(arm,p,q):
    d=root/f'bank-fused-peer-reference-{arm}-{p}-{q}'
    raw={}
    for row in (d/'run.log').read_text().splitlines():
        if row.startswith('dnbox-callback,'):
            _,marker,tick,cb,frame,us,late,guard,applied,half,deadline,a,b=row.split(',')
            key=(marker,int(frame))
            assert key not in raw
            raw[key]=(int(cb),int(applied),int(us),a,b)
    return raw
for p,q in [(657,900),(900,657)]:
    refs=[json.loads((root/f'proof-bank-fused-peer-reference-{a}-{p}-{q}.json').read_text()) for a in ['stock','fused']]
    assert refs[0]['fixture_hash']==refs[1]['fixture_hash'] and refs[0]['tape_hash']==refs[1]['tape_hash']
    off,on=(read(a,p,q) for a in ['stock','fused'])
    matched=[]
    for (kind,frame),s in off.items():
        if kind!='end' or s[1] or not actual_wet(s[3],p) or not actual_wet(s[4],q): continue
        c=on.get((kind,frame))
        if c is None or c[1] or c[0]!=s[0] or c[3:]!=s[3:]:continue
        key=('start',frame-512)
        if off[key][3:]!=on[key][3:]:continue
        matched.append(dict(frame=frame,stock_us=s[2],candidate_us=c[2],delta_us=c[2]-s[2]))
    print(json.dumps(dict(order=[p,q],matched_wet_callbacks=len(matched),first_match=matched[0] if matched else None,
      full_load=[z['verified_heavy'] for z in refs],initial=[z.get('first_full') for z in refs],
      peak_us=[z['playback_peak_us'] for z in refs],misses=[z['dma']['dma_failed_edge_count'] for z in refs],
      firmware_late=[z['firmware_late'] for z in refs],guard_count=[z['guard_count'] for z in refs],
      pcm_identical=refs[0]['pcm_sha256']==refs[1]['pcm_sha256'])))
