from pathlib import Path
from collections import Counter
import hashlib,json,re,struct,sys
from dma_score import score_dma_trace
p=Path(sys.argv[1])
sel=int(sys.argv[2])
def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
log=(p/'run.log').read_text()
assert 'usb: Configured' in log and 'flash: 0 erases / programs' in log
assert sha(p/'flash.bin')==(p/'original.sha').read_text().split()[0]
midi=[l.replace(' ','').lower() for l in re.findall(r'usb out: +([0-9A-Fa-f ]+)',log)]
assert midi=="913058 923058 913458 923458 913758 923758 913b58 923b58 913e58 923e58 914158 924158".split()
selector_events=re.findall(r'route selector (\d+) at tick (\d+)',log)
assert len(selector_events)==1 and int(selector_events[0][0])==sel
assert int(re.search(r'\[ *([0-9]+) ms\] usb: Configured',log).group(1)) < 8150
setup=int(selector_events[0][1])
sy={a[-1]:int(a[0],16) for l in (p/'symbols').read_text().splitlines() if len(a:=l.split())==3}
pcm=(p/'pcm.raw').stat().st_size
ram=(p/'ram').read_bytes()
assert pcm%2048==0 and len(ram)==0x100000
def u32(k,off=0): return struct.unpack_from('<I',ram,sy[k]+off-0x1c00000)[0]
assert u32('x0x_dbg')==0x44424731
assert ram[sy['eng_diag_s1_route']-0x1c00000]==sel
assert ram[sy['fm1_c1_on']-0x1c00000]==1
assert int(re.search(r', (\d+) packets out,',log).group(1)) > 0
assert int(re.search(r'audio peak over the last 0\.5 s: (\d+)',log).group(1)) > 0

original=p/'dma.jsonl'
header,*events,footer=map(json.loads,original.read_text().splitlines())
arms=[e for e in events if e['event']=='dma_epoch']
edges=[e for e in events if e['event']=='dma_edge']
period=33423360*(header['hz']//2880000000)
assert len(arms)==4 and [e['reason'] for e in arms]==['arm','disarm','reset','arm']
assert len(edges)==pcm//2048==footer['edges']
old=[e for e in edges if e['epoch']!=arms[-1]['epoch']]
assert len(old)==1 and old[0]['seq']==1 and old[0]['epoch']==arms[0]['epoch'] and old[0]['priming']
assert arms[0]['tick'] < old[0]['observed_tick'] < arms[1]['tick'] < arms[2]['tick'] < arms[3]['tick'] < setup
assert arms[3]['tick']*1000 < 8150*header['hz']
play_edges=edges[1:]
assert len(play_edges)>=402
assert all(x['event']=='dma_edge' for x in events[events.index(arms[3])+1:])
assert all(e['epoch']==arms[3]['epoch'] and e['seq']==i+1 and e['scheduled_tick']==arms[3]['tick']+i*period for i,e in enumerate(play_edges,1))
assert footer['next_scheduled_tick']==arms[3]['tick']+(len(play_edges)+1)*period and footer['tick']<footer['next_scheduled_tick']
assert footer['tick'] >= 13200*header['hz']//1000
filtered=p/'dma-steady-after-boot.jsonl'
filtered.write_text(''.join(json.dumps(x)+'\n' for x in (header,arms[3],*play_edges,{**footer,'edges':len(play_edges)})))
score=score_dma_trace(filtered,sy['abuf'],pcm//2048-1,include_failed_edges=True)
assert score['dma_scored_halves']>400
picked=Counter()
last=0
for ln in (p/'route.trace').read_text().splitlines():
    t,a,w,v=ln.split()
    t=int(t); a=int(a,16); v=int(v,16)
    assert t>=last
    last=t
    if a==sy['eng_c1_mask'] and t>=header['hz']*940//100:
        assert int(w)==1
        picked[v]+=1
expected={1:6,2:10}[sel&3]
assert picked[expected]>=100 and not picked[{1:10,2:6}[sel&3]], picked
assert picked.keys() <= {0, 4 if sel&3==1 else 8,expected}, picked
count=u32('eng_diag_commit_admits')
fail=u32('eng_diag_commit_failures')
assert fail==0 and ((count>100) if sel&4 else count==0), (sel,count,fail)
moved=u32('eng_diag_break_overlap')
assert ((moved>0) if sel&8 else moved==0),(sel,moved)
r=dict(diag_admissions=count,diag_failures=fail,diag_early_commits=u32('eng_diag_early_commits'),diag_break_overlap=moved,**score,peak_us=u32('x0x_dbg',8),guard=u32('eng_guard_count'),xruns=u32('audio_xruns'),
    arm_tick=arms[3]['tick'],boot_epochs=arms[:3],boot_edges=old,raw_dma_sha256=sha(original),selector_tick=setup,route_counts=picked,trace_sha256=sha(p/'route.trace'),
    pcm_sha256=sha(p/'pcm.raw'),ram_sha256=sha(p/'ram'),package_sha256=sha(p/'run.fwsc'),midi=midi)
print(json.dumps(r,indent=2))
