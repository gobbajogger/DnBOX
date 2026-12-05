"""Read matched native archives; compare terminal load separately from physical DMA."""
import argparse, hashlib, json, os, struct, subprocess, sys
from pathlib import Path

a=argparse.ArgumentParser(description=__doc__)
for i in ('run','elf','score_module_dir','check_load','layout','seed'):
    a.add_argument(i,type=Path)
args=a.parse_args()
symbols={}
for line in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',args.elf],text=True).splitlines():
    tok=line.split()
    if len(tok)==4:
        symbols[tok[-1]]=int(tok[0],16)
def hash_file(p):
    with p.open('rb') as fd:
        return hashlib.file_digest(fd,'sha256').hexdigest()
p=args.run
paths={x:p/x for x in ('dac.s16le','dma.jsonl','ram.bin','flash.bin','run.log')}
ram=paths['ram.bin'].read_bytes()
def words(sym,n=1):
    return struct.unpack_from('<'+'I'*n,ram,symbols[sym]-0x01c00000)
dbg=words('x0x_dbg',13)
assert dbg[0]==0x44424731
pcm_bytes=paths['dac.s16le'].stat().st_size
assert pcm_bytes and pcm_bytes%2048==0
sys.path.insert(0,str(args.score_module_dir))
from dma_score import score_dma_trace
dma=score_dma_trace(paths['dma.jsonl'],symbols['abuf'],pcm_bytes//2048)
load=json.loads(subprocess.check_output([sys.executable,'-B',str(args.check_load),
  str(args.layout),str(args.elf),str(paths['ram.bin']),'--programs','655','460',
  '--roots','48','52','55','59','62','65'],text=True))
assert load['load_verified']
assert dma['dma_scored_halves']>=1950
assert hash_file(args.seed)==hash_file(paths['flash.bin'])
print(json.dumps(dict(case='pro #655/#460',duration_ms=24000,phase_ms=5,
  peak_us=dbg[2],guard=words('eng_guard_count')[0],xruns=words('audio_xruns')[0],
  dma=dma,terminal_load=load,elf_sha256=hash_file(args.elf),
  firmware_gate_pass=dbg[2]<=10809 and words('eng_guard_count')[0]==0
                            and words('audio_xruns')[0]==0 and dma['dma_refill_verified'],
  artifact_sha256={k:hash_file(v) for k,v in paths.items()}),indent=2,sort_keys=True))
