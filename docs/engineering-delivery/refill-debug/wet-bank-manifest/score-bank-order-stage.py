from pathlib import Path
from hashlib import sha256
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'draft/docs/engineering-delivery/native-ble-prototype/integrated-good'))
from dma_score import score_dma_trace
labels={'01c3b8f0':'job_arg','01c3b8f4':'stage','01c3b5f4':'mask','01c3b5f1':'next'}
for p,q in [(891,317),(317,891)]:
    ref=root/f'bank-strict-peer-rebuilt-bank-pro-{p}-{q}'
    run=root/f'bank-strict-peer-rebuilt-order-stage-pro-{p}-{q}'
    for n in ('run.fwsc','flash.bin','tape.txt'):
        assert (run/n).read_bytes()==(ref/n).read_bytes()
    new=(run/'pcm.raw').read_bytes()
    assert len(new)%2048==0 and new==(ref/'pcm.raw').read_bytes()[:len(new)]
    raw=[json.loads(x) for x in (run/'dma.jsonl').read_text().splitlines()]
    old=[json.loads(x) for x in (ref/'dma.jsonl').read_text().splitlines()]
    assert 15_840_000_000<=raw[-1]['tick']<15_842_880_000
    assert len(new)//2048==len(raw)-3
    dmatch=next((i for i,(a,b) in enumerate(zip(raw[:-1],old)) if a!=b),len(raw)-1)
    assert dmatch>=374, ((p,q),dmatch)
    assert all(r['seq']==i for i,r in enumerate(raw[2:dmatch],1))
    score=score_dma_trace(run/'dma.jsonl',0x01c484cc,len(new)//2048,include_failed_edges=True)
    assert score['dma_traced_halves']==len(new)//2048
    callback=lambda d:[x for x in (d/'run.log').read_text().splitlines() if x.startswith('dnbox-callback,')]
    short,long=map(callback,(run,ref))
    cmatch=next((i for i,(a,b) in enumerate(zip(short,long)) if a!=b),len(short))
    assert cmatch>=735,((p,q),cmatch)
    assert short[723]==long[723]
    start,end=[next(x.split(',') for x in short if x.startswith(prefix) and x.split(',')[3]==str(n)) for prefix,n in [('dnbox-callback,start,',361),('dnbox-callback,end,',362)]]
    assert [int(r[4]) for r in (start,end)]==[184832,185344]
    t0,tf,t1=int(start[2]),int(start[10]),int(end[2])
    edge=[r for r in raw if r.get('seq')==363][0]
    assert edge['scheduled_tick']==tf and edge['covered_bytes']==2048
    rows=[]
    for line in (run/'run.log').read_text().splitlines():
        if not line.startswith('dnbox-onset-stage,'):continue
        _,t,c,spent,addr,v,cb,frame,arg,stage,mask,job=line.split(',')
        ti,co,sp,val,cb,fr,ar,st,ma,jo=map(int,(t,c,spent,v,cb,frame,arg,stage,mask,job))
        assert cb==361 and t0<=ti<t1 and 184832<=fr<185344 and co in (0,1) and addr in labels
        rows.append(dict(event=labels[addr],core=co,value=val,frame=fr,parent_tick=ti,peer_relative_slice_ticks=sp,us_from_start=round((ti-t0)/2880,3),us_to_flip=round((tf-ti)/2880,3),arg=ar,stage=st,mask=ma,job=jo))
    assert rows and len(rows)%13==0 and set(r['core'] for r in rows)=={0,1}
    for i in range(0,len(rows),13):
        group=rows[i:i+13]
        assert group[0]['event']=='job_arg' and len(group)==13
        assert [r['value'] for r in group if r['event']=='stage']==[0,1,2,3,4]
        assert len([r for r in group if r['event']=='mask'])==1
    print(json.dumps(dict(order=[p,q],edge=363,callback=362,frame=185344,byte_exact_prefix_halves=len(new)//2048,exact_callback_rows=cmatch,exact_raw_dma_edges=dmatch-2,
                          pcm_prefix_sha256=sha256(new).hexdigest(),return_margin_us=round((tf-t1)/2880,3),events=rows)))
