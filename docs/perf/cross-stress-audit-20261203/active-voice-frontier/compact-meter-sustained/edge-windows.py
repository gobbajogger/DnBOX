"""Split physical failures into fixed wall-time windows; not a cause attribution."""
import collections,gzip,json,sys
from pathlib import Path
parent=Path(sys.argv[1]); out={}
for mode in sys.argv[2:]:
 run=parent/mode
 score=json.loads((run/'score.json').read_text())
 failed=set(score['dma']['failed_edges'])
 counts=collections.Counter()
 with gzip.open(run/'run'/'dma.jsonl.gz','rt') as f:
  for line in f:
   e=json.loads(line)
   if e['event']!='dma_edge' or e['priming']: continue
   ms=e['scheduled_tick']/2_880_000
   if ms < 4400: group='before_held_notes'
   elif ms < 4700: group='held_before_first_burst'
   elif ms < 4820: group='first_kit_burst_plus_margin'
   elif ms < 6590: group='between_bursts'
   elif ms < 6700: group='second_kit_burst_plus_margin'
   else: group='post_bursts'
   counts[group,int(e['seq'] in failed)]+=1
 assert sum(v for (name,isfailed),v in counts.items() if isfailed)==len(failed)
 out[mode]={n:{'failure_count':counts[n,1]} for n,_ in counts}
print(json.dumps(out,indent=2,sort_keys=True))
