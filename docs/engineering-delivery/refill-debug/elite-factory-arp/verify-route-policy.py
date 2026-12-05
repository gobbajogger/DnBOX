from pathlib import Path
from runpy import run_path
import hashlib,json
root=Path(__file__).resolve().parent
read=run_path(str(root/'score-phase.py'))['read']
for lane in (2,900):
    native=root/'runs'/f'observed-{lane}'
    run=root/'policy-runs'/f'observed-{lane}'
    a,ae,ac=read(native); b,be,bc=read(run)
    for f in ('run.fwsc','flash.bin','tape.txt'):
        assert (native/f).read_bytes()==(run/f).read_bytes()
    diff=[ln.split(',')[1:] for ln in (run/'run.log').read_text().splitlines() if ln.startswith('dnbox-909-policy,')]
    assert diff or lane==900, 'no adaptive 909 decisions'
    moves=[]
    for tick,cb,frame,old,new,here,there in diff:
        tick,cb,frame,old,new,here,there=map(int,(tick,cb,frame,old,new,here,there))
        assert new==old^1 and here>there and there*32 < here*31 and there*16 >= here*15
        moves.append([cb,frame,old,new,here,there])
    peak=lambda rr:max(r[4] for r in rr if r[0]=='end')
    print(json.dumps(dict(lane=lane,decisions=len(moves),first=(moves[0] if moves else None),onset=[m for m in moves if m[1]==173312],peaks_us=[peak(ac),peak(bc)],misses=[a['failed_edges'],b['failed_edges']])))
