import gzip,hashlib,json,os,re,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(os.environ['R'])/'src/docs/engineering-delivery/synth-one-realtime-handoff/fixture'))
from dma_score import score_dma_trace
H=lambda x:hashlib.sha256(x).hexdigest()
if sys.argv[1]=='compare':
 o=Path(sys.argv[2]);c=sys.argv[3];out={}
 for m in ('pro','elite'):
  a,b=[json.loads((o/f'{t}-{m}-{c}.json').read_text()) for t in ('base','hp')]
  assert a['cadence']==b['cadence'] and a['input']==b['input'] and a['project_regions']==b['project_regions']
  f,g=map(set,(a['dma'].pop('failed_edges'),b['dma'].pop('failed_edges')))
  out[m]=dict(base=a,candidate=b,delta_peak_us=b['peak_us']-a['peak_us'],new_failed=sorted(g-f),recovered=sorted(f-g),whole_pcm_equal=a['pcm']==b['pcm'],arm_shift_ticks=b['arm']-a['arm'])
 (o/f'compare-{c}.json').write_text(json.dumps(out,indent=2)+'\n')
 print(c,{m:(r['base']['peak_us'],r['candidate']['peak_us'],r['base']['xrun'],r['candidate']['xrun'],len(r['new_failed']),len(r['recovered']),r['whole_pcm_equal']) for m,r in out.items()},flush=True)
else:
 e,o=map(Path,sys.argv[1:3]);t=sys.argv[3];r=o/'run'
 sy={x[-1]:int(x[0],16) for l in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',e],text=True).splitlines() if len(x:=l.split())==4}
 raw=gzip.decompress((r/'ram.bin.gz').read_bytes()); pcm=json.loads((r/'pcm-comparison.json').read_text())
 assert pcm['pcm_bytes']>0 and len(pcm['pcm_sha256'])==64
 assert len(raw)==1048576
 u=lambda s,i=0:struct.unpack_from('<I',raw,sy[s]-0x1c00000+4*i)[0]
 assert u('x0x_dbg')==0x44424731 and pcm['pcm_bytes']%2048==0
 class Trace:
  def read_bytes(self):return gzip.decompress((r/'dma.jsonl.gz').read_bytes())
  def read_text(self):return self.read_bytes().decode()
 trace=Trace()
 d=score_dma_trace(trace,sy['abuf'],pcm['pcm_bytes']//2048,include_failed_edges=True)
 assert d['dma_scored_halves'] in (668,669,670,671,2005,2007)
 ed=[x for l in trace.read_text().splitlines() if (x:=json.loads(l))['event']=='dma_edge']; first=ed[0]['scheduled_tick']
 cadence=H(json.dumps([(x['seq'],x['active_half'],x['scheduled_tick']-first) for x in ed]).encode())
 console=(r/'console.log').read_text()
 assert 'usb: Configured' in console
 sent=[x.lower() for x in re.findall(r'usb out: +([0-9A-Fa-f ]+)',console)]
 nor=(r/'flash.bin').read_bytes(); assert nor==(o/'stage/flash.bin').read_bytes()
 print(json.dumps(dict(peak_us=u('x0x_dbg',2),xrun=u('audio_xruns'),guard=u('eng_guard_count'),dma=d,pcm=pcm['pcm_sha256'],elf=H(e.read_bytes()),dma_sha=H(trace.read_bytes()),ram_sha=H(raw),package=H((o/'stage/run.fwsc').read_bytes()),nor_sha=H(nor),nor_unchanged=True,project_regions=H(nor[0x9d000:0xab000]+nor[0xad000:0xaf000]+nor[0xc2000:0xf4000]),arm=first,cadence=cadence,input=H(t.encode()),sent_rows=len(sent)),indent=2))
