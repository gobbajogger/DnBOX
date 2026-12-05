"""Score DMA and firmware counters for the exact joined Pro capture."""
import hashlib, json, os, struct, subprocess, sys
from pathlib import Path
out,elf,scorer,seed=map(Path,sys.argv[1:])
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(elf)=='a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a'
assert sha(seed)==sha(out/'flash.bin')=='4a4861ea4705140844b4fc4fc5d09a78a92e079fb9e3960a3c9e236b60e97537'
syms={}
for line in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',elf],text=True).splitlines():
    t=line.split()
    if len(t)==4: syms[t[3]]=int(t[0],16)
ram=(out/'ram.bin').read_bytes()
def word(s,i=0):return struct.unpack_from('<I',ram,syms[s]-0x1c00000+4*i)[0]
assert word('x0x_dbg')==0x44424731
sys.path.insert(0,str(scorer))
from dma_score import score_dma_trace
sz=(out/'dac.s16le').stat().st_size
assert sz%2048==0 and sz//2048>=669
dma=score_dma_trace(out/'dma.jsonl',syms['abuf'],sz//2048)
assert dma['dma_scored_halves']==669
peak,guard,xruns=word('x0x_dbg',2),word('eng_guard_count'),word('audio_xruns')
print(json.dumps(dict(case='Pro #656/#627',phase_ms=0,duration_ms=8500,
  peak_us=peak,guard=guard,xruns=xruns,dma=dma,
  audio_gate=peak<=10809 and not guard and not xruns and dma['dma_refill_verified'],
  artifact_sha256={k:sha(out/k) for k in ('dac.s16le','dma.jsonl','ram.bin','flash.bin','run.log','crops.json')}),indent=2,sort_keys=True))
