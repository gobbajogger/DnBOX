"""Require conditional note/frame+PCM parity in this 24 s fixture (not equal USB)."""
import hashlib, json, re, sys
from pathlib import Path
root=Path(sys.argv[1]); payload={}
for name in ('canonical','scalar'):
 d=root/f'1-{name}-observed'
 score=json.loads((d/'score.json').read_bytes())
 raw=(d/'run/run.log').read_bytes()
 assert score['dma']['dma_refill_verified'] and score['dma']['dma_scored_halves']==2007
 assert score['xrun']==score['guard']==score['dma']['dma_failed_edge_count']==0
 assert score['nor_unchanged']
 stream=json.loads((d/'run/pcm-comparison.json').read_bytes())
 assert stream['pcm_bytes']==4_114_432 and score['pcm']==stream['pcm_sha256']
 assert re.search(rb'^dnbox-usb-fixed-final,\d+,6,6,0,0$',raw,re.M)
 assert re.search(rb'^dnbox-elite-usb-window,[01],12683520000,12769920000,\d+,0$',raw,re.M)
 notes=[]
 for l in raw.decode().splitlines():
  if l.startswith('dnbox-elite-midi,') and ',s1-key,' in l:
   x=l.split(','); notes.append((int(x[9],16),int(x[10],16),int(x[4]),int(x[5])))
 assert [x[0] for x in notes]==[48,52,55,59,62,65]
 payload[name]=dict(score=score,stream=stream,applied_note_vel_half_frame=notes,
                    run_log_sha256=hashlib.sha256(raw).hexdigest(),
                    score_file_sha256=hashlib.sha256((d/'score.json').read_bytes()).hexdigest())
a,b=(payload[m] for m in ('canonical','scalar'))
assert a['score']['input']==b['score']['input'] and a['score']['project_regions']==b['score']['project_regions']
assert a['score']['cadence']==b['score']['cadence']
match=(a['stream']==b['stream'] and a['applied_note_vel_half_frame']==b['applied_note_vel_half_frame'])
payload['conditional_pcm_and_note_parity']=match
payload['establishes_equal_endpoint_ingress']=False
print(json.dumps(payload,indent=2,sort_keys=True))
sys.exit(0 if match else 2)
