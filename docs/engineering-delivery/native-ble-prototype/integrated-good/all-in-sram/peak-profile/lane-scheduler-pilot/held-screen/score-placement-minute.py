import os
from verify import *
p=Path(sys.argv[1])
plan=json.loads((p/'plan.json').read_text())
require(plan.get('window_ms')==[4500,64500] and len(plan['events'])==256,'Invalid duration or event plan')
log=(p/'run.log').read_text()
sent=[m.replace(' ','').lower() for m in re.findall(r'usb out: +([0-9A-Fa-f ]+)',log)]
require(sent==[m for _,m in plan['events']],'The 256 events did not match the plan')
require('flash: 0 erases / programs' in log,'Missing virtual storage receipt')
require(file_sha(p,'flash.bin')==(p/'original.sha').read_text().split()[0],'NOR changed')
sym={a[-1]:int(a[0],16) for l in (p/'symbols').read_text().splitlines() if len(a:=l.split())==3}
pcm=(p/'pcm.raw').stat().st_size;ram=(p/'ram').read_bytes()
require(pcm%2048==0 and len(ram)==0x100000,'Invalid DMA/PCM/RAM geometry')
def mem(name,off=0): return struct.unpack_from('<I',ram,sym[name]+off-0x1c00000)[0]
require(mem('x0x_dbg')==0x44424731,'Wrong firmware')
perf=ram[sym['perf_ctl']-0x1c00000:sym['perf_ctl']-0x1c00000+4]
require(perf==bytes.fromhex(os.environ["DNBOX_END_PERF"]),'Terminal performance controls not applied')
score=score_dma_trace(p/'dma.jsonl',sym['abuf'],pcm//2048,include_failed_edges=True)
failed=set(score.pop('failed_edges'))
h,*rows,end=map(json.loads,(p/'dma.jsonl').read_text().splitlines())
rate=h['hz']; epochs=[x for x in rows if x['event']=='dma_epoch']
require(len(epochs)==1 and epochs[0]['reason']=='arm','Expected one arm')
epoch=epochs[0]
edges=[x for x in rows if x['event']=='dma_edge']
period=33423360*(rate//2880000000)
require(all(x['seq']==i and x['scheduled_tick']==epoch['tick']+i*period for i,x in enumerate(edges,1)),'Unexpected absolute periods')
require(end['next_scheduled_tick']==epoch['tick']+(len(edges)+1)*period and end['tick']>=64500*rate//1000,'Truncated witness')
bins=[]
for lo in (4500,19500,34500,49500):
    a=[x['seq'] for x in edges if lo*rate//1000<=x['scheduled_tick']<(lo+15000)*rate//1000]
    require(len(a) in (1292,1293),'Invalid time window')
    bins.append({'from_ms':lo,'scored':len(a),'failed':sum(x in failed for x in a)})
n=sum(b['scored'] for b in bins)
require(n in (5170,5171),'Invalid active duration')
print(json.dumps(dict(id=p.name,bins=bins,active_scored=n,active_failed=sum(b['failed'] for b in bins),
  peak_us=mem('x0x_dbg',8),guard=mem('eng_guard_count'),xruns=mem('audio_xruns'),dma=score,
  epoch=epoch,perf_ctl=perf.hex(),artifacts={x:file_sha(p,x) for x in (*fields,'tape.txt')}),indent=2))
