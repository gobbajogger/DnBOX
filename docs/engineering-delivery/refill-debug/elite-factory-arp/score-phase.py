#!/usr/bin/env python3
"""Verify same-image observer parity and score measured callback boundaries."""
import json, sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0,str(root/'src/docs/engineering-delivery/native-ble-prototype/integrated-good'))
from dma_score import score_dma_trace

def read(run):
    pcm = (run/'pcm.raw').read_bytes()
    assert len(pcm) % 2048 == 0
    dma = run/'dma.jsonl'
    r = score_dma_trace(dma,0x01c484cc,len(pcm)//2048,include_failed_edges=True)
    raw = list(map(json.loads,dma.read_text().splitlines()))
    arm = raw[1]['tick']
    assert len([a for a in raw if a['event']=='dma_epoch'])==1
    assert raw[-1]['next_scheduled_tick']==arm+(r['dma_traced_halves']+1)*33423360
    edges=[a for a in raw if a['event']=='dma_edge']
    assert all(a['seq']==i and a['scheduled_tick']==arm+i*33423360 for i,a in enumerate(edges,1))
    rows = []
    for line in (run/'run.log').read_text().splitlines():
        if line.startswith('dnbox-callback,'):
            _,marker,tick,n,frame,usec,late,guard,applied,half,deadline,a,b=line.split(',')
            rows.append((marker,*map(int,[tick,n,frame,usec,late,guard,applied,half,deadline]),a,b))
    return r,edges,rows

def score(lane):
    ref = root/'runs'/('red-2' if lane==2 else 'unobserved-900')
    run = root/'runs'/f'observed-{lane}'
    info,edges,rows = read(run)
    for file in ('run.fwsc','flash.bin','pcm.raw','dma.jsonl','ram','tape.txt'):
        assert (run/file).read_bytes()==(ref/file).read_bytes(), f'Observer changed {file} for {lane}'
    assert len(rows)>900, f'No meaningful callback observations: {len(rows)}'
    starts={}
    callbacks=[]
    for row in rows:
        mark,tick,n,frame,us,late,guard,applied,half,deadline,a,b=row
        if mark=='start':
            assert n+1 not in starts
            starts[n+1]=row
        else:
            assert mark=='end' and n in starts
            s=starts.pop(n)
            assert tick>s[1] and frame-s[3]==512,(row,s)
            assert 0<=s[8]<2 and deadline>=s[9]
            callbacks.append((s,row))
    assert len(starts)<=1 # shot can end inside a render
    assert all(b[1][2]==a[1][2]+1 for a,b in zip(callbacks,callbacks[1:]))
    sel=11 if lane==2 else 10
    spans=[]
    for s,e in callbacks:
        p=e[sel].split('/')
        if int(p[0])!=899: continue
        end_pos=int(p[1])
        if end_pos==0:continue
        spans.append((e[3],end_pos,int(p[2]),int(p[3]),p[4],p[5],p[6],e[4],s[8]^1,s[9],e[1]))
    assert spans
    by_deadline={s[9]:(s,e) for s,e in callbacks}
    first_bad=next((edge for edge in edges if edge['seq'] in info['failed_edges']),None)
    if first_bad is not None:
        v=by_deadline.get(first_bad['scheduled_tick'])
        if v is not None:
            s,e=v
            assert first_bad['active_half']==(s[8]^1)
            info['first_bad_callback']={'start':s,'end':e}
    info['completed_callbacks']=len(callbacks)
    info['peak_us']=max(e[4] for _,e in callbacks)
    return info,spans

if __name__=='__main__':
    out=[]
    for lane in (2,900):
        info,spans=score(lane)
        out.append((info,spans))
        print(json.dumps(dict(order=lane,measurements=len(spans),first_full=next(x for x in spans if x[3]==6),terminal=spans[-1],**info)))
    a={x[1]:x for x in out[0][1] if x[3]}
    b={x[1]:x for x in out[1][1] if x[3]}
    matched=[(a[k],b[k]) for k in sorted(a.keys() & b.keys()) if a[k][2:7]==b[k][2:7]]
    first_bad=out[0][0].get('first_bad_callback')
    counterpart=[]
    if first_bad:
        end=first_bad['end']
        forward=next(row for row in out[0][1] if row[0]==end[3])
        counterpart=[row for row in out[1][1] if row[0]==forward[0]]
        print(json.dumps(dict(forward_first_bad=forward, mirror_same_drum_frame=counterpart,
             mirror_same_reported_arp_phase=[row for row in out[1][1] if row[1]==forward[1]],
             late_us=(end[1]-first_bad['start'][9])/2880)))
    print(json.dumps(dict(exact_s1_arp_phase_matches=len(matched),first_matches=matched[:3])))

    x={row[0]:row for row in out[0][1]}
    y={row[0]:row for row in out[1][1]}
    frames=sorted(x.keys() & y.keys())
    def first_change(test):
        return next(([x[k],y[k]] for k in frames if test(x[k],y[k])),None)
    print(json.dumps(dict(
        first_phase_change_on_same_drum_frame=first_change(lambda a,b:a[1]!=b[1]),
        first_held_input_change=first_change(lambda a,b:a[3:5]!=b[3:5]),
        first_generated_notes_change=first_change(lambda a,b:a[5:7]!=b[5:7])
    )))
