from hashlib import sha256
from pathlib import Path
from collections import defaultdict
import json
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / 'draft/docs/engineering-delivery/native-ble-prototype/integrated-good'))
from dma_score import score_dma_trace
from bank_clock import DMA_PERIOD, expected_flips
from bank_load import actual_wet

def load(name, single=False):
    d = root / name
    logs = (d/'run.log').read_text().splitlines()
    assert 'flash: 0 erases / programs' in logs
    callbacks = [x.split(',') for l in logs if (x:=l).startswith('dnbox-callback,')]
    onset = [x.split(',') for x in logs if x.startswith('dnbox-onset-stage,')]
    inject = [x.split(',') for x in logs if x.startswith('dnbox-near-intervention,')]
    pcm = (d/'pcm.raw').read_bytes()
    raw = [json.loads(l) for l in (d/'dma.jsonl').read_text().splitlines()]
    assert len(pcm) % 2048 == 0 and len(pcm)>0
    assert raw[-1]['event']=='dma_end'
    if single: assert 15840000000<=raw[-1]['tick']<15842880000
    e = [r for r in raw if r['event']=='dma_edge']
    arm, = [r['tick'] for r in raw if r['event']=='dma_epoch']
    assert len(e)==((raw[-1]['tick']-arm)//DMA_PERIOD if single else expected_flips(arm,raw[-1]['tick']))==len(pcm)//2048
    assert all(r['seq']==i and r['scheduled_tick']==arm+i*DMA_PERIOD for i,r in enumerate(e,1))
    assert raw[-1]['next_scheduled_tick']==arm+(len(e)+1)*DMA_PERIOD
    score = score_dma_trace(d/'dma.jsonl',0x01c484cc,len(pcm)//2048,include_failed_edges=True)
    assert score['dma_scored_halves']==len(e)-2
    return d, callbacks, onset, inject, pcm, raw, e, score

def prefix(a,b):
    return next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),min(len(a),len(b)))

for p,q,f,physical,ci,nspans in ((17,346,186368,369,364,2),(346,17,185856,367,363,3)):
    reference,native,reroute=[load(x,i!=0) for i,x in enumerate((
        f'bank-strict-peer-rebuilt-bank-pro-{p}-{q}',f'bank-near-route-native-pro-{p}-{q}',
        f'bank-near-route-reroute-pro-{p}-{q}'))]
    for name in ('run.fwsc','flash.bin','tape.txt'):
        assert len({sha256((r[0]/name).read_bytes()).hexdigest() for r in (reference,native,reroute)})==1
    same_cb=prefix(native[1],reference[1])
    same_dma=prefix(native[6],reference[6])
    assert same_cb>=2*ci+2 and same_dma>=physical+2
    assert native[4]==reference[4][:len(native[4])]
    assert native[3]==[] and len(reroute[3])==1
    mark,pc,cb,frame,arg,old,new=reroute[3][0][1:]
    assert pc in ('01c14fb0','0200d130')
    assert (cb,frame,arg,old,new)==(str(ci),str(f),'1048064','10','6')
    def callback(r):
        return (next(s for s in r[1] if s[1]=='start' and int(s[4])==f),
                next(s for s in r[1] if s[1]=='end' and int(s[4])==f+512))
    a,z=map(callback,(native,reroute))
    assert a[0]==z[0] and int(z[0][2])<=int(mark)<int(z[1][2])
    assert a[0][8]==z[0][8]==a[1][8]==z[1][8]=='1'
    assert all(actual_wet(row[1][11],p) and actual_wet(row[1][12],q) for row in (a,z))
    assert native[6][:physical-1]==reroute[6][:physical-1]
    assert native[4][:(physical-1)*2048]==reroute[4][:(physical-1)*2048]
    masks=lambda r: [(int(x[7]),int(x[5])) for x in r[2] if x[4]=='01c3b5f4' and int(x[6])==ci]
    assert len(masks(native))==nspans and all(m==10 for _,m in masks(native))
    assert masks(reroute)==[(f,6)]+masks(native)[1:]
    def read_row(r,s):
        t=int(s[0][10]); e,=[x for x in r[6] if x['scheduled_tick']==t]
        assert e['seq']==physical
        return dict(callback_us=int(s[1][5]), covered_bytes=e['covered_bytes'],
                    callback_to_flip_us=round((int(s[1][2])-t)/2880,3),
                    failed_at_target=physical in r[7]['failed_edges'], all_misses=r[7]['dma_failed_edge_count'],
                    applied_guard=int(s[1][8]), scored=r[7]['dma_scored_halves'])
    sizes=[len(r[4])//2048 for r in (native,reroute)]
    diff=[i+1 for i in range(min(sizes)) if native[4][i*2048:(i+1)*2048]!=reroute[4][i*2048:(i+1)*2048]]
    ed0,ed1=(set(r[7]['failed_edges']) for r in (native,reroute))
    print(json.dumps(dict(order=[p,q],frame=[f,f+512],changed_span=f,target_edge=physical,
        firmware_sha256=sha256((native[0]/'run.fwsc').read_bytes()).hexdigest(),
        input_tape_sha256=sha256((native[0]/'tape.txt').read_bytes()).hexdigest(),
        runner_sha256=sha256((root/'emu/target/release/fm1-live-near-route').read_bytes()).hexdigest(),
        native_exact_prefix=[same_cb,sizes[0],same_dma],native=read_row(native,a),reroute=read_row(reroute,z),
        masks=list(map(masks,(native,reroute))),end_lane_signatures_equal=a[1][11:]==z[1][11:],
        same_pcm=native[4]==reroute[4],same_failed_edge_ids=ed0==ed1,
        new_missed_edges=sorted(ed1-ed0),recovered_edges=sorted(ed0-ed1),
        first_pcm_difference=diff[0] if diff else None,intervention=reroute[3][0])))
