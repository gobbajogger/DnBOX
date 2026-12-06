from pathlib import Path
import json, sys
from bank_load import actual_wet
model=sys.argv[1] if len(sys.argv)>1 else 'pro'
assert model in ('pro','elite')
for p,q in [(863,637),(637,863)]:
    labels=(f'bank-strict-peer-rebuilt-bank-{model}-',f'bank-strict-peer-rebuilt-k2-{model}-')
    a,b=[json.loads(Path(f'proof-{name}-{model}-{p}-{q}.json').read_text()) for name in ('bank-rebuilt','bank-k2')]
    for key in ('fixture_hash','tape_hash','runner_sha256'):
        assert a[key]==b[key],key
    dirs=[Path(f'{label}{p}-{q}') for label in labels]
    src=[]
    for d in dirs:
        rows={}
        for line in (d/'run.log').read_text().splitlines():
            if not line.startswith('dnbox-callback,'):continue
            x=line.split(','); rows[x[1],int(x[4])]=x
        src.append(rows)
    matches=[]
    for (tag,frame),x in src[0].items():
        if tag!='end' or int(x[8]) or not(actual_wet(x[11],p) and actual_wet(x[12],q)):continue
        y=src[1].get((tag,frame)); began=[r.get(('start',frame-512)) for r in src]
        if y and not int(y[8]) and y[11:]==x[11:] and all(began) and began[0][11:]==began[1][11:]:
            matches.append((frame,int(x[5]),int(y[5])))
    pcm=[(d/'pcm.raw').read_bytes() for d in dirs]
    assert all(len(x)%2048==0 for x in pcm)
    ds=[i+1 for i in range(min(map(len,pcm))//2048) if pcm[0][2048*i:2048*(i+1)]!=pcm[1][2048*i:2048*(i+1)]]
    sa,sb=(set(x['dma']['failed_edges']) for x in (a,b))
    print(json.dumps(dict(order=[p,q],full_before_guard=[x['verified_heavy'] for x in (a,b)],
        matches=matches,peak_us=[x['playback_peak_us'] for x in (a,b)],misses=[len(sa),len(sb)],
        first_misses=[min(sa,default=None),min(sb,default=None)],guard=[x['guard_count'] for x in (a,b)],
        firmware_late=[x['firmware_late'] for x in (a,b)],
        added=sorted(sb-sa),recovered=sorted(sa-sb),
        audio_halves=[len(x)//2048 for x in pcm],first_changed_pcm=ds[0] if ds else None,
        differing_pcm=len(ds))))
