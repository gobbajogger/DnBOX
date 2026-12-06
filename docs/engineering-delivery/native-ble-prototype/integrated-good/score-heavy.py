#!/usr/bin/env python3
"""Independent DMA and matched active-window summary, without treating radio off as active."""
import hashlib,json,re,struct,sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'fixture'))
from dma_score import score_dma_trace
def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def result(p):
    log=(p/'run.log').read_text()
    m=re.findall(r'^\[\s*(\d+) ms\] usb out: (.*)$',log,re.M)
    assert len(m)==12
    assert 'flash: 0 erases / programs' in log
    assert sha(p/'flash.bin')==(p/'original.sha').read_text().split()[0]
    sy={a[-1]:int(a[0],16) for l in (p/'symbols').read_text().splitlines() if len(a:=l.split())==3}
    pcm=(p/'pcm.raw').stat().st_size;ram=(p/'ram').read_bytes()
    assert pcm%2048==0 and len(ram)==0x100000
    def u32(k,off=0): return struct.unpack_from('<I',ram,sy[k]+off-0x1c00000)[0]
    assert u32('x0x_dbg')==0x44424731
    score=score_dma_trace(p/'dma.jsonl',sy['abuf'],pcm//2048,include_failed_edges=True)
    failed=set(score.pop('failed_edges'))
    h,*events,footer=map(json.loads,(p/'dma.jsonl').read_text().splitlines())
    arms=[x for x in events if x['event']=='dma_epoch']
    assert len(arms)==1 and arms[0]['reason']=='arm'
    rate=h['hz']; assert rate in (2880000000,5760000000)
    active=[x['seq'] for x in events if x['event']=='dma_edge' and 4500*rate//1000<=x['scheduled_tick']<8500*rate//1000]
    assert len(active) in (344,345)
    return dict(id=p.name,peak_us=u32('x0x_dbg',8),xruns=u32('audio_xruns'),guard=u32('eng_guard_count'),
        hot_delta=u32('s1_hot_delta'),active_score=len(active),active_failed=sum(x in failed for x in active),
        **score,epoch=arms[0],midi=m,seeds=(root/'heavy'/(p.name+'.stage')).read_text().split(),
        sha256={k:sha(p/k) for k in ('pcm.raw','dma.jsonl','ram','flash.bin','run.fwsc')})
if __name__=='__main__':
    out={}
    for o in ('867-900','900-867'):
        r={m:result(root/'heavy'/f'{m}-{o}') for m in ('legacy','native','phaser')}
        assert all(x['midi']==r['legacy']['midi'] and x['seeds'][5]==r['legacy']['seeds'][5] for x in r.values())
        assert r['native']['seeds'][:6]==r['phaser']['seeds'][:6]
        out[o]=r
    print(json.dumps(out,indent=2))
