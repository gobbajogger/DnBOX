import json,sys, pathlib,subprocess,struct,hashlib
p=pathlib.Path(sys.argv[1])
root=pathlib.Path('/tmp/dnperf')
sys.path.insert(0,str(root/'src/docs/engineering-delivery/synth-one-realtime-handoff/fixture'))
from dma_score import score_dma_trace
nm='/workspace/scratch/3a7051e761a0/prereqs/jieli-linux-toolchains-20260730.1/pi32v2/bin/nm'
elf=root/'packed-room-frame-noise/build/nightly-direct-pro/smk37/x0x.elf'
syms={a[3]:int(a[0],16) for l in subprocess.check_output([nm,'-S',elf],text=True).splitlines() if len(a:=l.split())==4}
ram=(p/'ram.bin').read_bytes()
view=lambda name,fmt: struct.unpack_from(fmt,ram,syms[name]-0x01c00000)
v=view('x0x_dbg','<13I')
pcm=(p/'dac.s16le').read_bytes()
scored=score_dma_trace(p/'dma.jsonl',syms['abuf'],len(pcm)//2048,include_failed_edges=True)
failed=set(scored.pop('failed_edges'))
rows=[r for l in (p/'dma.jsonl').read_text().splitlines() if (r:=json.loads(l))['event']=='dma_edge']
window=[r for r in rows if 12_816_000_000+33_423_360<=r['scheduled_tick']<=17_856_000_000]
print(p,v, {k:view(k,'<I')[0] for k in ('eng_guard_count','audio_xruns')},scored,hashlib.sha256(pcm).hexdigest())
print('scope guarded-window edges',len(window),'failed',sum(r['seq'] in failed for r in window))
