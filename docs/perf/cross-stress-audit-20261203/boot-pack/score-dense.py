import gzip,hashlib,json,os,struct,subprocess,sys,tempfile
from pathlib import Path
b,r,old,e0=map(Path,sys.argv[1:])
o=Path((b/'replay-dense-pro-path.txt').read_text().strip())
e1=b/'build/nightly-direct-pro/smk37/x0x.elf'
sys.path.insert(0,str(r/'src/docs/engineering-delivery/synth-one-realtime-handoff/fixture'))
from dma_score import score_dma_trace
rows=[]; signals=[]; clock=[]
for p,e in ((old/'run',e0),(o,e1)):
 def read(k):
  m=p/k
  return m.read_bytes() if m.is_file() else gzip.open(str(m)+'.gz','rb').read()
 sy={}
 for l in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',e],text=True).splitlines():
  if len(t:=l.split())==4:sy[t[-1]]=int(t[0],16)
 ram=read('ram.bin'); pcm=read('dac.s16le'); signals.append(pcm)
 def u(s,i=0):return struct.unpack_from('<I',ram,sy[s]-0x1c00000+i*4)[0]
 assert u('x0x_dbg')==0x44424731
 dma=read('dma.jsonl')
 cc=[x for l in dma.splitlines() if (x:=json.loads(l))['event']=='dma_edge']
 first=cc[0]['scheduled_tick']; clock.append((first,[(x['seq'],x['active_half'],x['scheduled_tick']-first) for x in cc]))
 with tempfile.NamedTemporaryFile(dir="/tmp") as f:
  f.write(dma); f.flush()
  ss=score_dma_trace(Path(f.name),sy['abuf'],len(pcm)//2048,include_failed_edges=True)
 assert ss['dma_scored_halves']==669
 rows.append(dict(peak_us=u('x0x_dbg',2),xruns=u('audio_xruns'),guard=u('eng_guard_count'),
                  pcm_sha256=hashlib.sha256(pcm).hexdigest(), **ss))
assert clock[0][1]==clock[1][1]
a,c=rows; aa,bb=map(set,(a.pop('failed_edges'),c.pop('failed_edges')))
flash=(b/'dense-pro-virtual-nor.bin').read_bytes()
assert hashlib.sha256(flash).hexdigest()==(o/'pins.sha').read_text().split()[0]
print(json.dumps(dict(case='boot-packed dense Pro #656/#627',base=a,candidate=c,
    new_failed_edges=sorted(bb-aa),recovered=sorted(aa-bb),relative_dma_cadence_same=True,
    absolute_dma_shift_ticks=clock[1][0]-clock[0][0],pcm_byte_identical=signals[0]==signals[1],virtual_nor_unchanged=True),indent=2))
