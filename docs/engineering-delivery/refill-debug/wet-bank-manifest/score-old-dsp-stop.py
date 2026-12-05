"""Bound an emulator-only perturbation and keep logical and DMA misses separate."""
import json,sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'draft/docs/engineering-delivery/native-ble-prototype/integrated-good'))
from dma_score import score_dma_trace
artifacts=('run.fwsc','flash.bin','pcm.raw','dma.jsonl','ram','tape.txt')
def read(run):
    return (root/run/'run.log').read_text().splitlines()
def rows(log,tag):
    return [r.split(',') for r in log if r.startswith(tag+',')]
def witness(run):
    p=root/run
    pcm=(p/'pcm.raw').read_bytes();assert len(pcm)%2048==0
    ev=list(map(json.loads,(p/'dma.jsonl').read_text().splitlines()))
    dma=score_dma_trace(p/'dma.jsonl',0x01c484cc,len(pcm)//2048,include_failed_edges=True)
    head=[r for r in ev if r['event']=='dma_epoch']; assert len(head)==1
    epoch=head[0]['tick']
    edges=[r for r in ev if r['event']=='dma_edge'];assert len(edges)==498
    assert all(r['seq']==i and r['scheduled_tick']==epoch+i*33423360 for i,r in enumerate(edges,1))
    return ev,dma,pcm
stock_old='replay-stock-budget'; stock='replay-stock-dsp-on'
try_old='replay-candidate-budget'; off='replay-candidate-dsp-off'; on='replay-candidate-dsp-on'
for reference,probe in ((stock_old,stock),(try_old,off)):
    for f in artifacts:
        assert (root/reference/f).read_bytes()==(root/probe/f).read_bytes(),(probe,f)
    for tag in ('dnbox-callback','dnbox-onset-stage','dnbox-xip-miss','dnbox-peer-budget'):
        assert rows(read(reference),tag)==rows(read(probe),tag),(probe,tag)
assert not rows(read(stock),'dnbox-peer-dsp-recurrence')
old_recur=rows(read(off),'dnbox-peer-dsp-recurrence')
new_recur=rows(read(on),'dnbox-peer-dsp-recurrence')
assert len(old_recur)==11 and all(x[-1]=='0' for x in old_recur)
assert new_recur and all(x[-1]=='1' for x in new_recur)
for f in ('run.fwsc','flash.bin','tape.txt'):
    assert (root/off/f).read_bytes()==(root/on/f).read_bytes(),f
a,b=rows(read(off),'dnbox-callback'),rows(read(on),'dnbox-callback')
stop=next(i for i,r in enumerate(a) if r[1:5]==['start','16388955137','380','194560'])
assert a[:stop+1]==b[:stop+1]
e1,s1,p1=witness(off);e2,s2,p2=witness(on)
pre=lambda ev:[r for r in ev if r['event'] in ('dma_witness','dma_epoch') or
              (r['event']=='dma_edge' and r['seq']<=429)]
assert pre(e1)==pre(e2) and p1[:429*2048]==p2[:429*2048]
deadline=int(a[stop][10])
out=[]
for seq,events,dma,log in ((off,e1,s1,a),(on,e2,s2,b)):
    seen=[r for r in log if r[1]=='end' and r[3:5]==['381','195072']]
    assert len(seen)==1
    by={r['seq']:r for r in events if r['event']=='dma_edge'}
    assert by[430]['scheduled_tick']==deadline
    margins={}
    for i in range(429,435):
        r=by[i];w=r.get('last_write_tick')
        margins[i]=dict(covered_bytes=r['covered_bytes'],failed=i in dma['failed_edges'],
            last_store_margin_us=round((r['scheduled_tick']-w)/2880,3) if w else None)
    out.append(dict(run=seq,elapsed_us=int(seen[0][5]),return_margin_us=round((deadline-int(seen[0][2]))/2880,3),
       independent_misses=dma['dma_failed_edge_count'],edges=margins))
print(json.dumps(dict(arms=out,disabled_early_returns=len(new_recur),old_recurrences=old_recur,new_recurrences=new_recur)))
