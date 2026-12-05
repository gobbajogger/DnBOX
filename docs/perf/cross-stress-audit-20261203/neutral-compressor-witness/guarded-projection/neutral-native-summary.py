from pathlib import Path
import json,sys
p=Path(sys.argv[1]); result={}
for case in ('dense','hard','clean'):
 available={}
 for name in ('base','neutral-chicago-base','neutral-native'):
  f=p/f'{name}-pro-{case}.json'
  if f.is_file() and f.stat().st_size:
   available[name]=json.loads(f.read_text())
 compares={}
 for x,y in [('base','neutral-chicago-base'),('base','neutral-native'),('neutral-chicago-base','neutral-native')]:
  if x not in available or y not in available: continue
  a,b=available[x],available[y]
  assert a['input']==b['input'] and a['project_regions']==b['project_regions'] and a['cadence']==b['cadence']
  assert a['sent_rows']==b['sent_rows'] and a['nor_unchanged'] and b['nor_unchanged']
  f,g=map(set,(a['dma']['failed_edges'],b['dma']['failed_edges']))
  compares[x+' to '+y]=dict(peak_us=[a['peak_us'],b['peak_us']],xrun=[a['xrun'],b['xrun']],guard=[a['guard'],b['guard']],bad=[len(f),len(g)],new_failed_edges=sorted(g-f),recovered_edges=sorted(f-g),whole_pcm_identical=a['pcm']==b['pcm'],first_scheduled_edge_offset=b['arm']-a['arm'], relative_cadence_same=True)
 result[case]=dict(compare=compares,images={x:{k:v for k,v in z.items() if k!='dma'} for x,z in available.items()})
print(json.dumps(result,indent=2))
