import json,hashlib,sys,os,struct,subprocess
from pathlib import Path
c,r=map(Path,sys.argv[1:]);sys.path.insert(0,str(r/'src/docs/engineering-delivery/synth-one-realtime-handoff/fixture'))
from dma_score import score_dma_trace
out={}
for m,tag in (('elite','smk37-elite'),('pro','smk37')):
  o=c/f'hard-{m}'; e=c/f'build/nightly-direct-{m}'/tag/'x0x.elf'; run=o/'run'
  ref=r/f'packed-room-frame-noise-{m}-p867-900-directpair'/'unlike-full-baseline-0-8500'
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
  assert a['dma_scored_halves']==b['dma_scored_halves']==669
  unchanged=(run/'flash.bin').read_bytes()==(o/'stage/flash.bin').read_bytes()
  assert unchanged
  f,g=map(set,(a.pop('failed_edges'),b.pop('failed_edges')))
  def epochs(path):
    l=[json.loads(x) for x in path.read_text().splitlines()]
    e=[x for x in l if x['event']=='dma_edge']
    start=e[0]['scheduled_tick']
    return start,[(x['seq'],x['active_half'],x['scheduled_tick']-start) for x in e]
  s,x=epochs(ref/'dma.jsonl'); t,y=epochs(run/'dma.jsonl')
  assert x==y
  pp,qp=((fold/'dac.s16le').read_bytes() for fold in (ref,run))
  common=[i for i,_,_ in x if i>2 and i not in f|g]
  same=sum(pp[(i-1)*2048:i*2048]==qp[(i-1)*2048:i*2048] for i in common)
  out[m]={'baseline':a,'candidate':b,'new_failed':sorted(g-f),'recovered':sorted(f-g),
          'common_clean_halves':len(common),'common_clean_pcm_identical_halves':same,
          'same_complete_pcm':a['dac_pcm_sha256']==b['dac_pcm_sha256'],
          'delta_peak_us':b['peak_us']-a['peak_us'],'absolute_dma_arm_shift_ticks':t-s,
          'nor_unchanged':unchanged}

print(json.dumps(out,indent=2))
