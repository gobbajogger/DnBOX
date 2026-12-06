"""Bind passive MIDI events to the exact same-image replay before comparing render positions."""
import argparse, collections, gzip, hashlib, json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('scalar_plain',type=Path);a=p.parse_args()
read=lambda path:json.loads(path.read_text())
notes=[48,52,55,59,62,65]
out={}
for index,mode in enumerate(('canonical','scalar')):
 q=a.root/(mode+'-observed')
 base=a.root/'canonical-plain' if mode=='canonical' else a.scalar_plain
 assert (q/'score.json').read_bytes()==(base/'score.json').read_bytes()
 score=read(q/'score.json')
 receipt=read(q/'run/pcm-comparison.json'); baseline=read(base/'run/pcm-comparison.json')
 assert receipt==baseline and receipt['pcm_sha256']==score['pcm']
 for f,key in (('ram.bin.gz','ram_sha'),('dma.jsonl.gz','dma_sha')):
  x=gzip.decompress((q/'run'/f).read_bytes())
  assert x==gzip.decompress((base/'run'/f).read_bytes()) and hashlib.sha256(x).hexdigest()==score[key]
 assert score['nor_unchanged'] and not any((score['xrun'],score['guard'],score['dma']['dma_failed_edge_count']))
 provenance={Path(f).name:h for l in (q/'exact-provenance.sha').read_text().splitlines() for h,f in [l.split(maxsplit=1)]}
 assert provenance['flash.bin']==score['nor_sha']
 log=(q/'run'/'run.log').read_bytes()
 assert hashlib.sha256(log).hexdigest()==provenance['run.log']
 footer=None;events=[]
 for line in log.decode().splitlines():
  f=line.split(',')
  if f[0]=='dnbox-elite-midi-window':
   assert footer is None
   footer=list(map(int,f[1:]))
  if f[0]!='dnbox-elite-midi':continue
  _,tick,kind,addr,half,cursor,active,span,v0,v1,v2,v3=f
  events.append(dict(tick=int(tick),kind=kind,addr=int(addr,16),half=int(half),cursor=int(cursor),in_audio=int(active),
                     span=int(span,16),values=[int(k,16) for k in (v0,v1,v2,v3)]))
 assert footer==[index,12672000000,12772800000,len(events),0]
 seqs=collections.defaultdict(list)
 for e in events:
  k=e['kind']; f=e['values']
  if k in ('enqueue','dequeue'):
   if (f[0]>>8)&255!=0x91 or (f[0]>>24)&255!=88:continue
   e['note']=(f[0]>>16)&127
  elif k=='map':
   if f[3]!=88 or f[2] not in notes:continue
   e['note']=f[2]
  elif k=='s1-key':
   if f[2]!=88 or f[1] not in notes:continue
   e['note']=f[1]
  else:continue
  seqs[k].append(e)
 for k in ('enqueue','dequeue','map','s1-key'):
  assert [e['note'] for e in seqs[k]]==notes, (mode,k,seqs[k])
 for i in range(len(notes)):
  queue,consume,mapped,applied=(seqs[k][i] for k in ('enqueue','dequeue','map','s1-key'))
  assert queue['values'][0]==consume['values'][0]
  assert queue['tick']<=consume['tick']<=mapped['tick']<=applied['tick']
 out[mode]=dict(score=score,pcm=receipt,events=events,note_events=seqs,provenance=provenance)
print(json.dumps(out,sort_keys=True,indent=2))
