import json,hashlib,sys,os,struct,subprocess
from pathlib import Path
c,r=map(Path,sys.argv[1:]);sys.path.insert(0,str(r/'src/docs/engineering-delivery/synth-one-realtime-handoff/fixture'))
from dma_score import score_dma_trace
out={}
for m,tag,pin in (('elite','smk37-elite',10152),('pro','smk37',10141)):
  o=c/f'clean-{m}'; e=c/f'build/nightly-direct-{m}'/tag/'x0x.elf'; run=o/'run'
  ref=r/f'packed-room-frame-noise-{m}-p827-chi'/'noiselfo-0-8500'
  be=r/'packed-room-frame-noise'/f'build/nightly-direct-{m}'/tag/'x0x.elf'
  scores=[]
  for folder,elf in ((ref,be),(run,e)):
    sy={}
    for ln in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',elf],text=True).splitlines():
      if len(z:=ln.split())==4:sy[z[-1]]=int(z[0],16)
    b=(folder/'ram.bin').read_bytes(); word=lambda s,i=0:struct.unpack_from('<I',b,sy[s]-0x1c00000+4*i)[0]
    pcm=(folder/'dac.s16le').read_bytes(); assert len(pcm)%2048==0 and word('x0x_dbg')==0x44424731
    dma=score_dma_trace(folder/'dma.jsonl',sy['abuf'],len(pcm)//2048,include_failed_edges=True)
    scores.append(dict(peak_us=word('x0x_dbg',2), xruns=word('audio_xruns'),guard=word('eng_guard_count'),
                       dac_pcm_sha256=hashlib.sha256(pcm).hexdigest(), **dma))
  a,b=scores
  assert a['peak_us']==pin and a['dma_scored_halves']==671 and a['dma_refill_verified']
  unchanged=(run/'flash.bin').read_bytes()==(o/'stage/flash.bin').read_bytes()
  assert unchanged
  out[m]={'baseline':a,'candidate':b,'candidate_pass_this_control':b['peak_us']<=10809 and b['guard']==0 and b['xruns']==0
          and b['dma_failed_edge_count']==0 and b['dma_scored_halves']==671
          and a['dac_pcm_sha256']==b['dac_pcm_sha256'],'nor_unchanged':unchanged}
print(json.dumps(out,indent=2))
