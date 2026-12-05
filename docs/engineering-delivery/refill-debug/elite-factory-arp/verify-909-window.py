from pathlib import Path
from runpy import run_path
import json
root=Path(__file__).resolve().parent
read=run_path(str(root/'score-phase.py'))['read']
base=root/'runs/observed-2'
test=root/'window-runs/observed-2'
a,ae,ac=read(base); b,be,bc=read(test)
lines=(test/'run.log').read_text().splitlines()
changes=[line.split(',')[1:] for line in lines if line.startswith('dnbox-909-intervention,')]
assert len(changes)>1, f'expected follow-through over multiple buffers, found {len(changes)}'
frames=[]
for tick,pc,frame,n,old,new in changes:
    assert pc=='0200d130' and (n,old,new)==('256','6','7')
    frames.append(int(frame))
assert frames==sorted(set(frames)) and frames[0]==173312 and frames[-1]<=178944
for f in ('run.fwsc','tape.txt','flash.bin'):
    assert (base/f).read_bytes()==(test/f).read_bytes()
assert ae[:339]==be[:339]
assert (base/'pcm.raw').read_bytes()[:339*2048]==(test/'pcm.raw').read_bytes()[:339*2048]
prefix=lambda rows: [r for r in rows if r[2]<338 or (r[2]==338 and r[0]=='end')]
assert prefix(ac)==prefix(bc)
peaks=[max(r[4] for r in rows if r[0]=='end') for rows in (ac,bc)]
print(json.dumps(dict(pinned='313404e9a8bc0fc3f62d8a0bd7da49c1cf2807d2',frames=frames,peaks_us=peaks,base=a,candidate=b)))
