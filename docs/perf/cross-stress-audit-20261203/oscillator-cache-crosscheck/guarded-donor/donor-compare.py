import json,sys
from pathlib import Path
p=Path(sys.argv[1])
out={}
for name in ('dense','hard','clean'):
 rows={}
 for v in ('base','donor','donorosc'):
  z=p/f'{v}-pro-{name}.json'
  if z.is_file() and z.stat().st_size:
   rows[v]=json.loads(z.read_text())
 for dst,src in [('donor','base'),('donorosc','donor'),('donorosc','base')]:
  if not {src,dst}.issubset(rows):continue
  a,b=rows[src],rows[dst]
  assert all(a[k]==b[k] for k in ('input','project_regions','cadence','sent_rows'))
  assert a['nor_unchanged'] and b['nor_unchanged']
  aa,bb=map(set,(a['dma']['failed_edges'],b['dma']['failed_edges']))
  add={k:[r[k] for r in (a,b)] for k in ('peak_us','xrun','guard','pcm','sent_rows','elf','package','dma_sha','ram_sha','nor_sha')}
  add.update(failed_edges=[len(aa),len(bb)], scored=[a['dma']['dma_scored_halves'],b['dma']['dma_scored_halves']],new_failed=sorted(bb-aa),recovered=sorted(aa-bb),whole_pcm_equal=a['pcm']==b['pcm'], first_scheduled_edge_shift_ticks=b['arm']-a['arm'], identical_relative_cadence=True, intended_input_sha=a['input'], project_regions_sha=a['project_regions'],nor_unchanged=True)
  out[f'{name}:{src}->{dst}']=add
print(json.dumps(out,indent=2))
