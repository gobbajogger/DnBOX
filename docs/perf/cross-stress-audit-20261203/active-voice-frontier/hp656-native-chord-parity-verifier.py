"""Prove native HP execution and report PCM from the stopped-transport chord."""
import gzip,json,hashlib,sys,re
from pathlib import Path
p=Path(sys.argv[1]); data={}
for side in ('baseline','hp3'):
 d=p/f'hp656-isolated-{side}'
 score=json.loads((d/'score.json').read_text())
 assert score['nor_unchanged'] and score['dma']['dma_refill_verified']
 assert score['xrun']==score['guard']==score['dma']['dma_failed_edge_count']==0
 f=d/'run/run.log.gz'; l=gzip.decompress(f.read_bytes()).decode().splitlines()
 assert any(x.startswith('dnbox-usb-fixed-final,') and x.endswith(',6,6,0,0') for x in l)
 footer=[];counts=[0,0]
 for row in l:
  x=row.split(',')
  if x[0]=='dnbox-pc-count-window':footer=list(map(int,x[1:]));continue
  if x[0]=='dnbox-pc-count' and int(x[2],16)==0x01c0e81e:counts[int(x[1])]+=int(x[3])
 assert footer[:2]==[13000000000,13200000000] and counts[0]>0
 ra=json.loads((d/'isolated-state.json').read_text())
 assert ra['lanes'][0]['program']==656 and ra['lanes'][0]['roots']==[48,52,55,59,62,65]
 assert ra['lanes'][0]['room_on']==ra['lanes'][0]['delay_on']==1
 assert not re.search(r'usb in:\s+fa\b',(d/'run/console.log').read_text(),re.I), 'Unexpected recorded transport start'
 assert ra['triggered_909_808']==[1,0] and ra['peak_909_808_A_B_BREAK'][:2]==[7,0]
 assert ra['peak_909_808_A_B_BREAK'][3:]==[0,0]
 data[side]=dict(score=score,hp_entry_by_core=counts,window=footer,load=ra,log_sha256=hashlib.sha256(f.read_bytes()).hexdigest())
a,b=[data[k]['score'] for k in ('baseline','hp3')]
assert a['input']==b['input'] and a['project_regions']==b['project_regions'] and a['cadence']==b['cadence']
print(json.dumps(dict(pair=data,isolated_pcm_equal=a['pcm']==b['pcm']),indent=2))
