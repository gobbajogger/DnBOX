#!/usr/bin/env python3
"""Extract and enforce the pinned Pro diagnostic matrix. Never emits a release package."""
import hashlib, json, sys
from pathlib import Path
root=Path(sys.argv[1])
expect_sha={'dry':'3098010cc12f23d1bf4ec8c1b1ddf35502792da3bdd93e38a21ba6a43f10d13b',
            'wet':'5fd609cd1f2fe9e4e70e08893a9760e287c2d37912812d09a3cb477c943945b6'}
expect_emu='fdd1504d8801a69a95c24226357f4b202bbaa345565c80a1bbf861f69a287017'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows={}
for p in sorted(root.glob('*-*-*/receipt.json')):
    out=p.parent
    tag,m,scene=out.name.rsplit('-',2)
    if tag.startswith('trace'):continue
    r=json.loads(p.read_text()); inputs=(out/'inputs.sha256').read_text().splitlines()
    known=[sha(root/f'{tag}-{m}.fwsc'),sha(root/f'ctl-{m}.bin'),sha(root/f'nor-{m}.bin'),
           expect_emu,expect_sha[scene],sha(root/f'{tag}-{m}.elf')]
    assert [l.split()[0] for l in inputs]==known,out
    assert 'Transport started' in (out/'transport').read_text()
    kit=json.loads((out/'drum-witness.json').read_text())
    assert len(kit['hits_808'])>=4 and len(kit['hits_909'])>=4 and all(k['ms']>4415 for key in ('hits_808','hits_909') for k in kit[key])
    if scene=='wet':
        w=json.loads((out/'wet-witness.json').read_text())
        assert w['factory']==607 and any(w['delay_taps']) and any(w['room_taps'])
    assert r['raw_frames']==233823 and r['midi_notes']==6 and r['synth_gates']==[[i,1] for i in (48,52,55,59,62,67)]
    rows[out.name]={'peak_us':r['peak_us'],'late':r['parity_late'],'stale':r['stale_spans'],'halves':r['halves'],
        'timing_pass':r['peak_us']<=10809 and r['halves']==391 and not any(r[k] for k in ('parity_late','stale_spans','in_render','worker_gave_up'))}
print(json.dumps(rows,indent=2))
