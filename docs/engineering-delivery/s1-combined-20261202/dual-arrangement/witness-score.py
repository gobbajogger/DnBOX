import os,sys,struct,hashlib,subprocess
from pathlib import Path
rt=Path(__file__).resolve().parent
sys.path.insert(0,str(rt/'src/docs/engineering-delivery/synth-one-realtime-handoff/fixture'))
from dma_score import score_dma_trace
nm=str(Path(os.environ['JIELI_TOOLCHAIN'])/'pi32v2/bin/nm')
for d in sorted(rt.glob('*-*/witness-*/ram.bin')):
 folder=d.parent
 cfg,model,case=folder.parent.name.split('-',2)
 tag='smk37-elite' if model=='elite' else 'smk37'
 syms={}
 for l in subprocess.check_output([nm,'-S',rt/cfg/'build'/('nightly-direct-'+model)/tag/'x0x.elf'],text=True).splitlines():
  x=l.split()
  if len(x)==4:syms[x[3]]=int(x[0],16)
 r=d.read_bytes()
 v=struct.unpack_from('<13I',r,syms['x0x_dbg']-0x1c00000)
 assert v[0]==0x44424731
 p=folder/'dac.s16le'; a=p.read_bytes()
 counts={k:struct.unpack_from('<I',r,syms[k]-0x1c00000)[0] if k in syms else -1 for k in ('eng_guard_count','audio_xruns')}
 try:m=score_dma_trace(folder/'dma.jsonl',syms['abuf'],len(a)//2048)
 except ValueError as e:m={'score_error':str(e)}
 print(folder.parent.name,folder.name,f'halves={v[1]} max_us={v[2]} late={v[5]} last_us={v[8]} pct={v[9]*100>>8} q8={v[9]} guard={counts["eng_guard_count"]} xruns={counts["audio_xruns"]}',m,hashlib.sha256(a).hexdigest())
