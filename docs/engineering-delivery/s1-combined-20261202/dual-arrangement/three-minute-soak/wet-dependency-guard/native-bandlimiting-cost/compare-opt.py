#!/usr/bin/env python3
from verify import *
order=sys.argv[1]
candidate=sys.argv[2] if len(sys.argv)>2 else 'cold'
b=root/'runs'/('base-'+order); c=root/'runs'/(candidate+'-'+order)
def load(p):
    log=(p/'run.log').read_text()
    events=[l for l in log.splitlines() if 'usb out:' in l]
    require(len(events)==12,'Missing event tape')
    require('flash: 0 erases / programs' in log,'Missing unchanged virtual NOR certification')
    require(file_sha(p,'flash.bin')==(p/'original.sha').read_text().split()[0],'NOR modified')
    syms={w[-1]:int(w[0],16) for l in (p/'symbols').read_text().splitlines() if len(w:=l.split())==3}
    pcm=(p/'pcm.raw').read_bytes();ram=(p/'ram').read_bytes()
    require(len(pcm)%2048==0 and len(ram)==0x100000,'Unexpected capture geometry')
    def mem(sym,offset=0):
        return struct.unpack_from('<I',ram,syms[sym]+offset-0x1c00000)[0]
    require(mem('x0x_dbg')==0x44424731,'Expected firmware magic not observed')
    score=score_dma_trace(p/'dma.jsonl',syms['abuf'],len(pcm)//2048,include_failed_edges=True)
    require(650<=score['dma_traced_halves']<=690,'Wrong capture size')
    facts=dict(score,peak_us=mem('x0x_dbg',8),guard=mem('eng_guard_count'),xruns=mem('audio_xruns'))
    cap=[json.loads(l) for l in (p/'dma.jsonl').read_text().splitlines()]
    epoch=next(x for x in cap if x['event']=='dma_epoch')
    facts.update(pcm_sha=sha(pcm),epoch=epoch,artifacts={x:file_sha(p,x) for x in fields},usb_ms=next(l for l in log.splitlines() if 'usb: Configured' in l).split(' ms]')[0][1:].strip())
    return facts,pcm,events
a,pa,ea=load(b);o,po,eo=load(c)
require(ea==eo,'Changed inputs')
base_meta=(root/'runs'/(b.name+'.stage')).read_text().split()
opt_meta=(root/'runs'/(c.name+'.stage')).read_text().split()
require(base_meta[:6]==opt_meta[:6],'Changed project/legacy controller/loader')
first=next((i//2048+1 for i,(l,r) in enumerate(zip(pa,po)) if l!=r),None)
af=set(a.pop('failed_edges'));of=set(o.pop('failed_edges'))
print(json.dumps(dict(order=order,candidate=candidate,base=a,opt=o,peak_delta_us=o['peak_us']-a['peak_us'],
                      dma_arm_delta_ticks=o['epoch']['tick']-a['epoch']['tick'],
                      pcm_equal=pa==po,first_diff_pcm_half=first,new_failed_edges=sorted(of-af),recovered_edges=sorted(af-of)),indent=2))
