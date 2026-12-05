import os, sys, re, json, struct, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dma_score import score_dma_trace
root=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def load(path):
    log=(path/'run.log').read_text()
    pcm=(path/'pcm.raw').read_bytes()
    ram=(path/'ram').read_bytes()
    addr={parts[-1]:int(parts[0],16) for line in (path/'symbols').read_text().splitlines() if len(parts:=line.split())==3}
    def v(sym,off=0): return struct.unpack_from('<I',ram,addr[sym]-0x1c00000+off)[0]
    assert len(pcm)%2048==0 and v('x0x_dbg')==0x44424731
    d=score_dma_trace(path/'dma.jsonl',addr['abuf'],len(pcm)//2048,include_failed_edges=True)
    records=[json.loads(line) for line in (path/'dma.jsonl').read_text().splitlines()]
    d['peak_us']=v('x0x_dbg',8)
    d['xruns']=v('audio_xruns')
    d['guard']=v('eng_guard_count')
    d['pcm_sha256']=sha(pcm)
    d['epoch']=next(x for x in records if x['event']=='dma_epoch')
    d['dma_sha256']=sha((path/'dma.jsonl').read_bytes())
    d['midi']=[ln for ln in log.splitlines() if 'usb out:' in ln]
    assert len(d['midi'])==12, d['midi']
    assert "flash: 0 erases / programs" in log
    assert sha((path/'flash.bin').read_bytes())==(path/'original.sha').read_text().split()[0]
    return d, pcm
for order in ('867-900','900-867'):
    a, ab=load(root/'smoke'/('base-'+order))
    b, bb=load(root/'smoke'/('crush-'+order))
    af=set(a.pop('failed_edges')); bf=set(b.pop('failed_edges'))
    first=next((i//2048+1 for i,(l,r) in enumerate(zip(ab,bb)) if l!=r),None)
    print(json.dumps({'order':order,'base':a,'candidate':b,'same_dma_epoch':a['epoch']==b['epoch'],
                      'pcm_equal':ab==bb,'first_different_pcm_half':first,
                      'new_failed_edges':sorted(bf-af),'recovered_edges':sorted(af-bf)},sort_keys=True))
