"""Read-only receipt regeneration for the paired fixed-shift Pro trial."""
import hashlib,json,os,struct,subprocess,sys
from pathlib import Path
r=Path('/tmp/dnperf')
src=r/'src/docs/engineering-delivery'
sys.path.insert(0,str(src/'synth-one-realtime-handoff/fixture'))
from dma_score import score_dma_trace

def digest(data): return hashlib.sha256(data).hexdigest()
def filehash(p): return digest(p.read_bytes())
def score(elf,folder):
    symbols={}
    for line in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',elf],text=True).splitlines():
        fields=line.split()
        if len(fields)==4:symbols[fields[3]]=int(fields[0],16)
    ram=(folder/'ram.bin').read_bytes()
    dac=(folder/'dac.s16le').read_bytes()
    get=lambda k,o=0:struct.unpack_from('<I',ram,symbols[k]-0x01c00000+o)[0]
    assert get('x0x_dbg') == 0x44424731
    assert len(dac)%2048==0
    return dict(peak_us=get('x0x_dbg',8),guard=get('eng_guard_count'),xrun=get('audio_xruns'),
        nor_no_writes='flash: 0 erases / programs' in (folder/'run.log').read_text(),
        dma=score_dma_trace(folder/'dma.jsonl',symbols['abuf'],len(dac)//2048),
        artifact_sha256={k:filehash(folder/k) for k in ('dac.s16le','dma.jsonl','ram.bin','run.log','flash.bin')})

base_cfg='packed-room-frame-noise'
cand_cfg='chicagofixed64diag'
elf_suffix='build/nightly-direct-pro/smk37/x0x.elf'
el={k:r/c/elf_suffix for k,c in [('base',base_cfg),('candidate',cand_cfg)]}
result={'app_xip_free':{'base':84,'candidate':1044},'pool_margin':{'base':688,'candidate':688},
        'permanent':{'base':51188,'candidate':51188},'delay_backed':{'base':84816,'candidate':84856},
        'elf_sha256':{k:filehash(e) for k,e in el.items()},'replays':{}}
assert result['elf_sha256']=={'base':'a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a',
                              'candidate':'66ed4ea702912ee3a16dff32c12a97956d8b7949125ad32369870c96e943e339'}
for case,num,stock in [('p627-wet-chi',627,'noise-wet627-0-8500'),('p827-chi',827,'noiselfo-0-8500')]:
    bf=r/f'{base_cfg}-pro-{case}'
    cf=r/f'{cand_cfg}-pro-{case}'
    b=bf/stock
    c=cf/'fixed64-diagnostic-0-8500'
    assert (cf/'flash.bin').read_bytes()==(c/'flash.bin').read_bytes()
    old, new=((d/'flash.bin').read_bytes() for d in (bf,cf))
    assert len(old)==len(new)==1048576
    for lo,hi in ((0x9d000,0xb9000),(0xbb000,0x100000)):
        assert old[lo:hi]==new[lo:hi],(case,lo,hi)
    load=(r/'packed-noise-wet627-measure/wet-load.py' if num==627 else
        src/'s1-combined-20261202/dual-arrangement/small-step-oscillator/check-load-mixed.py')
    load_report=subprocess.check_output([sys.executable,'-B',str(load),str(r/'layout/target-layout.bin'),
        str(el['candidate']),str(c/'ram.bin'),'--programs',str(num),'0','--roots','48','52','55','59','62','65'],text=True)
    sb,sc=score(el['base'],b),score(el['candidate'],c)
    result['replays'][case]={'duration_ms':8500,'phase_ms':0,'clock_mhz':360,
        'base':sb,'candidate':sc,'active_load':json.loads(load_report),'project_sha256':digest(new[0x9d000:0xad000]),
        'dac_identical':(b/'dac.s16le').read_bytes()==(c/'dac.s16le').read_bytes(),
        'peak_delta_us':sc['peak_us']-sb['peak_us']}
print(json.dumps(result,indent=2,sort_keys=True))
