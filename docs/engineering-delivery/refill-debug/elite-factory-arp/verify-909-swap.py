from pathlib import Path
from runpy import run_path
import json, sys

root=Path(__file__).resolve().parent
read=run_path(str(root/'score-phase.py'))['read']
for i,(lane,old,new) in enumerate(((2,6,7),(900,11,10))):
    base=root/'runs'/f'observed-{lane}'
    test=root/sys.argv[1]/f'observed-{lane}'
    a,ae,ac=read(base); b,be,bc=read(test)
    lines=(test/'run.log').read_text().splitlines()
    changes=[line.split(',')[1:] for line in lines if line.startswith('dnbox-909-intervention,')]
    assert len(changes)==1, f'wanted one 909-only intervention, found {len(changes)}'
    tick,pc,frame,n,before,after=changes[0]
    assert (int(frame),int(n),int(before),int(after))==(173312,256,old,new),changes
    assert int(pc,16) in (0x0200d130,0x01c14fb0)
    for f in ('run.fwsc','flash.bin','tape.txt'):
        assert (base/f).read_bytes()==(test/f).read_bytes(),f
    # Sound, released state and completion are identical up through the unchanged prefix.
    assert ae[:339]==be[:339]
    assert (base/'pcm.raw').read_bytes()[:339*2048]==(test/'pcm.raw').read_bytes()[:339*2048]
    onset=lambda rows: next(r for r in rows if r[0]=='start' and r[2]==338)
    assert onset(ac)==onset(bc)
    complete=lambda rows: next(r for r in rows if r[0]=='end' and r[2]==339)
    ar,br=complete(ac),complete(bc)
    # Match both part snapshots, including phase, note counts, and final returns.
    assert ar[3]==br[3] and ar[10:12]==br[10:12],(ar,br)
    stages=[row.split(',') for row in lines if row.startswith('dnbox-onset-stage,') and row.split(',')[6:8]==['338','173312']]
    assert sum(row[4]=='01c3b5f4' and int(row[5])==new for row in stages)==1
    assert sum(row[4]=='01c3b8f4' and row[5]=='1' and int(row[2])==(new&1) for row in stages)==1
    start=onset(bc)
    print(json.dumps(dict(lane=lane,move=[old,new],intervention_tick=int(tick),pc=pc,change_us=br[4]-ar[4],render_us=[ar[4],br[4]],slack_us=[(start[9]-row[1])/2880 for row in (ar,br)], guard=[ar[6],br[6]],missed_e340=[340 in r['failed_edges'] for r in [a,b]],total_missed=[a['dma_failed_edge_count'],b['dma_failed_edge_count']])))
