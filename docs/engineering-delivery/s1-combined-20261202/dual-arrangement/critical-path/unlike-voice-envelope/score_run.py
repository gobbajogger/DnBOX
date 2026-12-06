from pathlib import Path
import json,hashlib,struct,subprocess,sys
root=Path('/tmp/dnperf')
sys.path.insert(0,str(root/'src/docs/engineering-delivery/synth-one-realtime-handoff/fixture'))
from dma_score import score_dma_trace
sys.path.insert(0,str(root/'diagnostics-2254-checkpoint/matrix'))
from native_load_profiles import read_evidence
out=Path(sys.argv[1]); expected=[int(x) for x in sys.argv[2:]] or [657,900]
elf=root/'packed-room-frame-noise/build/nightly-direct-pro/smk37/x0x.elf'
nm='/workspace/scratch/3a7051e761a0/prereqs/jieli-linux-toolchains-20260730.1/pi32v2/bin/nm'
syms={a[3]:int(a[0],16) for l in subprocess.check_output([nm,'-S',elf],text=True).splitlines() if len(a:=l.split())==4}
ram=(out/'ram.bin').read_bytes()
def val(name,offset=0):
 return struct.unpack_from('<I',ram,syms[name]-0x01c00000+offset)[0]
pcm=(out/'dac.s16le').read_bytes()
has=lambda filename:hashlib.sha256((out/filename).read_bytes()).hexdigest()
w=score_dma_trace(out/'dma.jsonl',syms['abuf'],len(pcm)//2048,include_failed_edges=False)
h,*rows,end=[json.loads(l) for l in (out/'dma.jsonl').read_text().splitlines()]
epoch,= [r for r in rows if r['event']=='dma_epoch']
edges=[r for r in rows if r['event']=='dma_edge']
assert len(edges)==671 and len(pcm)==671*2048
assert all(r['seq']==i and r['scheduled_tick']==epoch['tick']+33423360*i for i,r in enumerate(edges,1))
assert end['next_scheduled_tick']==epoch['tick']+33423360*672
assert val('x0x_dbg')==0x44424731
load=read_evidence((root/'layout/target-layout.bin').read_bytes(),elf,ram,nm)
assert [v['program'] for v in load['lanes']]==expected
assert all(v['status']==1 and v['kind']==2 and v['arp_on']==0 and v['roots']==[48,52,55,59,62,65] and v['active_voices']==6 and v['room_on']==1 and v['delay_on']==1 for v in load['lanes'])
assert load['triggered_909_808']==[11,11] and load['loops']==5 and all(load['peak_909_808_A_B_BREAK'])
data=dict(peak_us=val('x0x_dbg',8),xruns=val('audio_xruns'),guard=val('eng_guard_count'),
    guard_applied=ram[syms['guard_applied']-0x01c00000],dma=w,load=load,
    hashes={f:has(f) for f in ('flash.bin','ram.bin','dac.s16le','dma.jsonl')})
print(json.dumps(data,indent=2))
