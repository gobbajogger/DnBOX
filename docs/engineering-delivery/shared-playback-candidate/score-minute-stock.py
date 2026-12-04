from pathlib import Path
import collections, hashlib, json, re, struct, sys
from dma_score import score_dma_trace
p=Path(sys.argv[1])
SHA=lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
log=(p/'run.log').read_text()
assert 'usb: Configured' in log and 'flash: 0 erases / programs' in log
assert SHA(p/'flash.bin')==(p/'original.sha').read_text().split()[0]
events=[(int(t),v.replace(' ','').lower()) for t,v in re.findall(r'\[ *(\d+) ms\] usb out: +([0-9A-Fa-f ]+)',log)]
want=[(int(x.split(':')[0]),x.split(':')[1]) for x in (p/'tape.txt').read_text().strip().split(';')]
assert len(events)==len(want)==256 and [v for _,v in events]==[v for _,v in want],len(events)
sy={a[-1]:int(a[0],16) for l in (p/'symbols').read_text().splitlines() if len(a:=l.split())==3}
pcm=(p/'pcm.raw').stat().st_size
ram=(p/'ram').read_bytes()
assert pcm%2048==0 and len(ram)==0x100000
def u32(k,off=0): return struct.unpack_from('<I',ram,sy[k]+off-0x1c00000)[0]
assert u32('x0x_dbg')==0x44424731
assert ram[sy['fm1_c1_on']-0x1c00000]==1
raw=p/'dma.jsonl'
h,*body,foot=map(json.loads,raw.read_text().splitlines())
rate=h['hz']
arms=[e for e in body if e['event']=='dma_epoch']
edges=[e for e in body if e['event']=='dma_edge']
old=[e for e in edges if e['epoch']!=arms[-1]['epoch']]
assert [e['reason'] for e in arms]==['arm','disarm','reset','arm']
assert len(old)==1 and old[0]['seq']==1 and old[0]['priming']
assert arms[-1]['tick']<8150*rate//1000 and len(edges)==foot['edges']==pcm//2048
period=33423360*(rate//2880000000)
play=edges[1:]
assert body[body.index(arms[3])+1:]==play
assert all(e['epoch']==arms[3]['epoch'] and e['seq']==i+1 and e['scheduled_tick']==arms[3]['tick']+i*period for i,e in enumerate(play,1))
assert foot['tick']>=69200*rate//1000 and foot['next_scheduled_tick']==arms[3]['tick']+(len(play)+1)*period and foot['tick']<foot['next_scheduled_tick']
virtual=p/'dma-steady-after-boot.jsonl'
virtual.write_text(''.join(json.dumps(x)+'\n' for x in (h,arms[-1],*play,{**foot,'edges':len(play)})))
score=score_dma_trace(virtual,sy['abuf'],len(play),include_failed_edges=True)
failed=set(score.pop('failed_edges'))
active=[]
for ms in (9200,24200,39200,54200):
    e=[x['seq'] for x in play if ms*rate//1000<=x['scheduled_tick']<(ms+15000)*rate//1000]
    assert len(e) in (1292,1293)
    active.append({'from_ms':ms,'scored':len(e),'failed':sum(i in failed for i in e)})
assert sum(b['scored'] for b in active) in (5170,5171)
perf=ram[sy['perf_ctl']-0x1c00000:sy['perf_ctl']-0x1c00000+4]
wantperf=bytes.fromhex('337f4d00' if p.name.endswith('867-900') else '4d00337f')
assert perf==wantperf,(perf.hex(),wantperf.hex())
print(json.dumps(dict(id=p.name,peak_us=u32('x0x_dbg',8),guard=u32('eng_guard_count'),xruns=u32('audio_xruns'),active=active,score=score,
    perf_ctl=perf.hex(),arm_tick=arms[-1]['tick'],events=events,boot_state=arms[:3],
    raw_sha={n:SHA(p/n) for n in ('dma.jsonl','pcm.raw','run.fwsc','route.trace','flash.bin','tape.txt','ram')}),indent=2))
