from pathlib import Path
from hashlib import sha256
from runpy import run_path
import json
root=Path(__file__).resolve().parent
known = [
 ['caf439bb93a44b2e4b877d49ad8b58106013e6c0b6d576cf4703d998721ee17b','453f1a0e9bbf2f4867aa1dd904c3746cf98895d4418807978e871c60a90f2a80','68eb7d16abdc319983ecc676722289153054f33ea1aa9ee16e57731c7dd0e514','0961e397e7118cb7d86695ce5d7b5f96124ac9c6fb0f4f7c4a96f8bcdcc7b9fb'],
 ['e0d7fd18aba9956e610c7dfac0077542c3690ac42665aab99fd9cc0ce08cc094','75f072d233be983397f60c8d5c9955486d247b11f38b9a67b406c8065b785b6a','eb9da76c47fc81667e08f7480ff6371f7279d1d927c86973220df42f1cec634b','078a446b58fdd29d70c45eeb16b0bc03b3ea9bf6e2684b4b3d0a8e9089f1dc7d']]
read=run_path(str(root/'score-phase.py'))['read']
receipt=json.loads((root/'onset-receipt.json').read_text())
for i,lane in enumerate((2,900)):
    run=root/'runs'/f'observed-{lane}'
    actual=[sha256((run/f).read_bytes()).hexdigest() for f in ('tape.txt','pcm.raw','dma.jsonl','ram')]
    assert actual==known[i],(actual,known[i])
    score,_,callbacks=read(run)
    for marker in ('start','end'):
        row=receipt[marker][i]
        assert tuple(row) in callbacks
    assert score['dma_failed_edge_count']==[9,0][i]
    prefix='dnbox-onset-stage,'
    rows=[x[len(prefix):].split(',') for x in (run/'run.log').read_text().splitlines() if x.startswith(prefix)]
    assert rows and any(row[1]=='1' for row in rows if int(row[6]) in (173568,173056))
    print(json.dumps(dict(order=lane,row_count=len(rows),columns=['soc_tick','core','slice_ticks','address','new_value','callback_count','drum_frame','job_arg','stage','mask','next'],rows=rows)))
