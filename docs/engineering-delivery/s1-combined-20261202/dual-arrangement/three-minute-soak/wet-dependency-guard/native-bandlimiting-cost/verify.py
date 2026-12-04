#!/usr/bin/env python3
from pathlib import Path
import bisect, json, os, re, struct, sys, hashlib
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'fixture'))
from dma_score import score_dma_trace
def sha(data): return hashlib.sha256(data).hexdigest()
def file_sha(d,p): return sha((d/p).read_bytes())
def require(cond,msg):
    if not cond: raise ValueError(msg)
fields=('dma.jsonl','pcm.raw','ram','flash.bin','run.fwsc')
def comparable(b,o):
    log_b=(b/'run.log').read_text().splitlines(); log_o=(o/'run.log').read_text().splitlines()
    for x in fields: require(file_sha(o,x)==file_sha(b,x),f'Different {x}: {o}')
    require([l for l in log_b if 'usb out:' in l]==[l for l in log_o if 'usb out:' in l]
       and len([l for l in log_b if 'usb out:' in l])==12,'Different input event tapes')
    require(all(any('flash: 0 erases / programs' in x for x in logs) for logs in (log_b,log_o)),
                'Virtual NOR write report missing')
    return log_o

def stage(order):
    b=root/'runs'/('base-'+order); o=root/'runs'/('stage-'+order)
    log=comparable(b,o)
    data=[json.loads(l) for l in (b/'dma.jsonl').read_text().splitlines()]
    sym={p[-1]:int(p[0],16) for l in (b/'symbols').read_text().splitlines() if len(p:=l.split())==3}
    pcm=(b/'pcm.raw').stat().st_size
    require(pcm%2048==0,'Odd PCM sample geometry')
    score=score_dma_trace(b/'dma.jsonl',sym['abuf'],pcm//2048,include_failed_edges=True)
    require(score['dma_traced_halves']==671,'Unexpected short replay length')
    r=next(x for x in data if x['event']=='dma_witness')
    ticks_per_us=r['hz']/1_000_000
    require(ticks_per_us in (2880,5760),'Unexpected tick scale')
    edges={x['seq']:x for x in data if x['event']=='dma_edge'}
    fails=set(score.pop('failed_edges'))
    st=None; callbacks=[]; matched=0; observed_edges=[]
    flag=sym['x0x_dbg']+16
    for m in log:
        cols=re.match(r'^dnbox-stage (\d+) (\w+) (\d+) (\[.*\])$',m)
        if not cols: continue
        tick,addr,edge,value=cols.groups(); tick=int(tick); addr=int(addr,16); edge=int(edge)
        inside,h,fw_us,delta,guard,xrun=json.loads(value)
        if st is not None and delta!=st[2]:
            stable_hot=False
        if edge:
            require(edge in edges and tick==edges[edge]['observed_tick'],'Stage events do not match exact DMA ticks')
            matched+=1
            if st is not None: observed_edges.append(edge)
        if addr!=flag: continue
        require(inside in (0,1),'Invalid in_audio')
        if inside:
            require(st is None,'Recursive or missing callback close')
            st=(tick,h,delta,guard,xrun); observed_edges=[]; stable_hot=True
        elif st is not None:
            start,no,hot,oldguard,oldx=st
            require(h==no+1 and tick>start,'Bad logical callback closure')
            require(abs((tick-start)/ticks_per_us-fw_us)<80,'Stage bracket does not track render timing')
            callbacks.append(dict(lo=start,hi=tick,callback=no,hot=hot,end_hot=delta,
                         duration_us=(tick-start)/ticks_per_us,fw_us=fw_us,stable_hot=stable_hot,
                         dma_edges=list(observed_edges),failed_edges=[e for e in observed_edges if e in fails],
                         guard0=oldguard,guard1=guard,xrun0=oldx,xrun1=xrun))
            st=None
    require(matched>=400 and len(callbacks)>250,'Incomplete stage observation')
    eligible=[x for x in callbacks if x['failed_edges'] and x['stable_hot'] and x['hot']==x['end_hot'] and x['lo']>=int(4400*ticks_per_us*1000)]
    require(eligible,'No closed failed callback after held MIDI')
    peak=max(eligible,key=lambda a:a['fw_us'])
    mx=lambda name,off=0:struct.unpack_from('<I',(b/'ram').read_bytes(),sym[name]+off-0x1c00000)[0]
    score.update(peak_fw_us=mx('x0x_dbg',8),guard=mx('eng_guard_count'),xruns=mx('audio_xruns'))
    return dict(order=order,peak=peak,verified_stage_callbacks=len(callbacks),aligned_edges=matched,
                ticks_per_us=ticks_per_us,dma_score=score,artifacts={x:file_sha(b,x) for x in fields})

if __name__=='__main__':
    print(json.dumps(stage(sys.argv[1]),indent=2))
