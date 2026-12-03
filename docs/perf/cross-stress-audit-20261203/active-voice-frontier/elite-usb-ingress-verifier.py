"""Correlate bus acceptance, timer eligibility, FIFO enqueue and renderer application."""
import argparse,gzip,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('usb',type=Path);p.add_argument('midi',type=Path);a=p.parse_args()
old=json.loads((a.midi/'paired-midi-receipt.json').read_text())
notes=[48,52,55,59,62,65]
summary={}
for index,mode in enumerate(('canonical','scalar')):
 q=a.usb/(mode+'-observed'); b=a.midi/(mode+'-observed')
 score=json.loads((q/'score.json').read_text())
 assert (q/'score.json').read_bytes()==(b/'score.json').read_bytes()
 assert (q/'run/pcm-comparison.json').read_bytes()==(b/'run/pcm-comparison.json').read_bytes()
 assert (q/'run/scalar-window.s16le').read_bytes()==(b/'run/scalar-window.s16le').read_bytes()
 for name in ('ram.bin.gz','dma.jsonl.gz'):
  assert gzip.decompress((q/'run'/name).read_bytes())==gzip.decompress((b/'run'/name).read_bytes())
 assert score['nor_unchanged']
 pins={Path(f).name:h for l in (q/'exact-provenance.sha').read_text().splitlines() for h,f in [l.split(maxsplit=1)]}
 assert pins['flash.bin']==score['nor_sha']
 log=(q/'run'/'run.log').read_bytes(); assert hashlib.sha256(log).hexdigest()==pins['run.log']
 footer=None; rows=[]; midi=[]
 for line in log.decode().splitlines():
  cols=line.split(',')
  if cols[0]=='dnbox-elite-midi':
   midi.append(cols)
  if cols[0]=='dnbox-elite-usb-window':
   assert footer is None
   footer=list(map(int,cols[1:]))
  if cols[0]!='dnbox-elite-usb': continue
  kind=cols[1];tick=int(cols[2]); assert 12683520000<=tick<12769920000
  row=dict(kind=kind,tick=tick)
  if kind=='host':
   ms,target,word=cols[3:]; raw=bytes.fromhex(word)
   assert len(raw)>0 and int(target)<=tick
   row.update(requested_ms=int(ms),requested_tick=int(target),hex=raw.hex())
  elif kind=='out':
   frame,ep,result,word=cols[3:]; raw=bytes.fromhex(word)
   assert ep=='1' and len(raw)%4==0
   row.update(sie_frame=int(frame),endpoint=int(ep),reply=result,hex=raw.hex())
  else:
   assert kind in ('gate','poll')
   addr,irq,active,due,half=cols[3:];assert irq in ('0','1') and active in ('0','1')
   row.update(pc=int(addr,16),irq=int(irq),in_audio=int(active),usb_due=int(due),half=int(half))
  rows.append(row)
 assert footer==[index,12683520000,12769920000,len(rows),0] and rows
 old_lines=[l.split(',') for l in (b/'run'/'run.log').read_text().splitlines() if l.startswith('dnbox-elite-midi,')]
 assert old_lines==midi, 'Combined observer changed MIDI observation'
 wanted={n:dict() for n in notes}
 for row in rows:
  if row['kind']=='host':
   raw=bytes.fromhex(row['hex'])
   if len(raw)==3 and raw[0]==0x91 and raw[1] in wanted:
    assert 'host' not in wanted[raw[1]]
    wanted[raw[1]]['host']=row
  if row['kind']=='out':
   raw=bytes.fromhex(row['hex'])
   for j in range(0,len(raw),4):
    word=raw[j:j+4]
    if word[1]==0x91 and word[2] in wanted:
     wanted[word[2]].setdefault('out',[]).append(row|{'word':word.hex()})
 for n in notes:
  note=wanted[n]
  assert 'host' in note and len([o for o in note['out'] if o['reply']=='ack'])==1
  note['ack']=next(o for o in note['out'] if o['reply']=='ack')
  for m in ('enqueue','dequeue','s1-key'):
   note[m]=next(e for e in old[mode]['note_events'][m] if e['note']==n)
  assert note['host']['tick']<=note['ack']['tick']<=note['enqueue']['tick']<=note['dequeue']['tick']<=note['s1-key']['tick']
 summary[mode]=dict(transport=rows,traced_input=score['input'],same_image_score=score,notice=wanted,provenance=pins)
print(json.dumps(summary,indent=2,sort_keys=True))
