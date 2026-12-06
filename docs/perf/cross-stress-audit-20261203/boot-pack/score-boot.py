import gzip,hashlib,json,os,struct,subprocess,sys
from pathlib import Path
c,r=map(Path,sys.argv[1:3]); model=sys.argv[3]
tag='smk37' if model=='pro' else 'smk37-elite'
p=Path((c/f'replay-{model}-path.txt').read_text().strip()); e=c/f'build/nightly-direct-{model}'/tag/'x0x.elf'
sys.path.insert(0,str(r/'src/docs/engineering-delivery/synth-one-realtime-handoff/fixture'))
from dma_score import score_dma_trace
sy={}
for ln in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',e],text=True).splitlines():
 if len(z:=ln.split())==4:sy[z[-1]]=int(z[0],16)
read=lambda k: (p/k).read_bytes() if (p/k).exists() else gzip.open(p/(k+'.gz'),'rb').read()
ram=read('ram.bin')
u=lambda s,i=0:struct.unpack_from('<I',ram,sy[s]-0x1c00000+4*i)[0]
assert u('x0x_dbg')==0x44424731
pcm=read('dac.s16le'); assert len(pcm)%2048==0
hash_=lambda x:hashlib.sha256(x).hexdigest()
dma=score_dma_trace(p/'dma.jsonl',sy['abuf'],len(pcm)//2048)
base=(r/f'packed-room-frame-noise-{model}-p827-chi'/'noiselfo-0-8500'/'dac.s16le').read_bytes()
assert hash_(base)=='b350728482c4fca2f2d610bb4be4ba5f5834f0517d415f84a62995977f9589ed'
nor=((c/'stage-pro' if model=='pro' else p/'stage')/'flash.bin').read_bytes()
expected=(p/'pins.sha').read_text().split()[0]; assert hash_(nor)==expected
print(json.dumps(dict(model=model,booted_strict=True,peak_us=u('x0x_dbg',2), guard=u('eng_guard_count'),xruns=u('audio_xruns'),
    dma=dma,pcm_equal_to_baseline=pcm==base, pcm_sha256=hash_(pcm),flash_unchanged=True),indent=2))
