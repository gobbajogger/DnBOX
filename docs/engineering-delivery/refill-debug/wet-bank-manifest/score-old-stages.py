from pathlib import Path
from hashlib import sha256
import json,sys
from collections import Counter
root=Path(__file__).resolve().parent
docs=root/'draft/docs/engineering-delivery'
sys.path.insert(0,str(docs/'native-ble-prototype/integrated-good'))
from dma_score import score_dma_trace
saved=json.loads((docs/'refill-debug/wet-bank-manifest/cold-quiet-old-receipt.jsonl').read_text().splitlines()[0])
assert saved['lane']==867
artifacts=('run.fwsc','flash.bin','pcm.raw','dma.jsonl','ram','tape.txt')
labels={'01c3b8f0':'job_arg','01c3b8f4':'stage','01c3b5f4':'mask','01c3b5f1':'next'}
reports=[]
for arm,key,ticks in (
    ('stock','stock',(16388952662,16422351315,16422375390)),
    ('candidate','nearest',(16388955137,16422384402,16422377978))):
    plain=root/f'replay-{arm}-plain'
    trace=root/f'replay-{arm}-trace'
    digest={}
    for f in artifacts:
        p=(plain/f).read_bytes(); assert p and p==(trace/f).read_bytes(), (arm,f)
        digest[f]=sha256(p).hexdigest()
    want=saved[key]
    assert digest['pcm.raw']==want['pcm_sha256'],(arm,digest['pcm.raw'])
    audio=(trace/'pcm.raw').stat().st_size
    assert audio%2048==0
    dma=score_dma_trace(trace/'dma.jsonl',0x01c484cc,audio//2048,include_failed_edges=True)
    assert dma==want['dma'],(arm,dma)
    rows=list(map(json.loads,(trace/'dma.jsonl').read_text().splitlines()))
    epoch=[r for r in rows if r['event']=='dma_epoch']
    assert len(epoch)==1
    origin=epoch[0]['tick']
    flips=[r for r in rows if r['event']=='dma_edge']
    assert all(r['seq']==i and r['scheduled_tick']==origin+i*33423360 for i,r in enumerate(flips,1))
    assert rows[-1]['next_scheduled_tick']==origin+(len(flips)+1)*33423360
    assert any(r['scheduled_tick']==ticks[2] for r in flips)
    source=[a.splitlines() for a in ((plain/'run.log').read_text(),(trace/'run.log').read_text())]
    calls=[[r.split(',') for r in s if r.startswith('dnbox-callback,')] for s in source]
    assert calls[0]==calls[1] and len(calls[1])>800
    for n,(beg,end) in enumerate(zip(calls[1][::2],calls[1][1::2])):
        assert beg[1]=='start' and end[1]=='end' and int(end[3])==int(beg[3])+1
        assert int(end[4])==int(beg[4])+512 and (n==0 or int(beg[3])==last)
        last=int(end[3])
    peaks=[int(row[5]) for row in calls[1] if row[1]=='end']
    assert max(peaks)==want['peak_us']
    sr=[r for r in calls[1] if r[1:5]==['start',str(ticks[0]),'380','194560']]
    er=[r for r in calls[1] if r[1:5]==['end',str(ticks[1]),'381','195072']]
    assert len(sr)==len(er)==1 and int(sr[0][10])==ticks[2],(arm,sr,er)
    assert sr[0][8]==er[0][8]=='1' # Guard already applies in both inputs.
    deltas=[]
    assert not any(line.startswith('dnbox-onset-stage,') for line in source[0])
    for line in source[1]:
        if not line.startswith('dnbox-onset-stage,'):continue
        _, t, core, spent, addr, v, cb, frame, arg, stage, mask, job=line.split(',')
        t,core,spent,v,cb,frame,arg,stage,mask,job=map(int,(t,core,spent,v,cb,frame,arg,stage,mask,job))
        assert ticks[0]<=t<ticks[1] and cb==380 and 194560<=frame<195072,(arm,line)
        assert addr in labels and core in (0,1)
        # For the peer, the parent SoC tick is the slice start, not its event timestamp.
        deltas.append(dict(soc_tick=t,core=core,slice_spent_ticks=spent,elapsed_us=round((t-ticks[0])/2880,3),
            to_flip_us=round((ticks[2]-t)/2880,3),event=labels[addr],val=v,frame=frame,job_arg=arg,stage_before=stage,mask=mask,next=job))
    assert {d['core'] for d in deltas}=={0,1}
    assert {d['val'] for d in deltas if d['event']=='stage'}.issuperset({0,1,2,3,4}),(arm,deltas)
    starts=[d for d in deltas if d['event']=='job_arg']
    assert all(d['core']==0 for d in starts)
    spans=[(d['frame'],(d['val']&255) or 256) for d in starts]
    assert spans==[(194560,46),(194606,210),(194816,256)],(arm,spans)
    pieces=[]
    for i,begin in enumerate(starts):
        lo=deltas.index(begin)
        hi=deltas.index(starts[i+1]) if i+1<len(starts) else len(deltas)
        part=deltas[lo:hi]
        assert [d['val'] for d in part if d['event']=='mask']==[10]
        assert [d['val'] for d in part if d['event']=='stage']==[0,1,2,3,4]
        assert [d['core'] for d in part if d['event']=='stage']==[0,0,1,0,1]
        pieces.append(part)
    reports.append(dict(arm=arm,artifact_hashes=digest,callback_rows=len(calls[1]),target=[sr[0],er[0]],source_dma_failures=dma['dma_failed_edge_count'],
      schedule_margin_us=round((ticks[2]-ticks[1])/2880,3),events=deltas))
for arm in reports:print(json.dumps(arm,separators=(',',':')))
