from pathlib import Path
from collections import Counter
import hashlib,json,re,struct,sys
from dma_score import score_dma_trace
p=Path(sys.argv[1])
sel=int(sys.argv[2])
order=tuple(map(int,sys.argv[3].split('-')))
assert order in ((35,38),(38,35)) and sel in (9,10,13,14)
route=7 if sel in (9,13) else 11
prefix_on=sel in (13,14)
def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
log=(p/'run.log').read_text()
assert 'usb: Configured' in log and 'flash: 0 erases / programs' in log
assert sha(p/'flash.bin')==(p/'original.sha').read_text().split()[0]
midi=[l.replace(' ','').lower() for l in re.findall(r'usb out: +([0-9A-Fa-f ]+)',log)]
midi_observed_ms=[int(t) for t in re.findall(r'\[ *(\d+) ms\] usb out: +',log)]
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
assert ram[sy['fm1_c1_gave_up']-0x1c00000]==0
assert struct.unpack_from('<hh',ram,sy['bass_named_preset']-0x1c00000)==order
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
picked=Counter(); last=0; span=None; spans=[]
gate=header['hz']*9100//1000
symbols={sy[name]:name for name in ('eng_c1_mask','eng_808_split','eng_808_peer_ticks','eng_job_arg','eng_stage','eng_c1_next')}
assert len(symbols)==6
for ln in (p/'route.trace').read_text().splitlines():
    t,a,w,v=ln.split()
    t=int(t); a=int(a,16); v=int(v,16)
    assert t>=last
    last=t
    name=symbols[a]
    if name=='eng_job_arg' and int(w)==4:
        if span is not None: spans.append(span)
        span={'start_tick':t,'arg':v,'route':None,'mode3':0,'ticks':[],
              'stages':[],'cursor':[]}
        continue
    if span is None: continue
    if name=='eng_c1_mask' and int(w)==1:
        if span['route'] is None: span['route']=v
        elif v==0: span['worker_fallback']=True
    elif name=='eng_808_split' and int(w)==1 and v==3: span['mode3']+=1
    elif name=='eng_808_peer_ticks' and int(w)==4: span['ticks'].append(v)
    elif name=='eng_stage' and int(w)==4: span['stages'].append(v)
    elif name=='eng_c1_next' and int(w)==1: span['cursor'].append(v)
measure=[x for x in spans if x['start_tick']>=gate]
assert len(measure)>=100
assert all(x['route'] is not None and x['route']&~route==0 and not x.get('worker_fallback') for x in measure)
for x in measure: picked[x['route']]+=1
assert picked[route]>0 and any(x['route']==route and 5 in x['cursor'] for x in measure)
mode3=[x for x in measure if x['mode3']]
assert all(x['route']==route and x['arg']&0xff==0 and x['mode3']==1 and len(x['ticks'])==1 and x['ticks'][0]>0
           and x['stages']==[0,1,2,3,4] and 5 in x['cursor'] for x in mode3)
assert not any(x['ticks'] for x in measure if not x['mode3'])
assert bool(mode3)==prefix_on
r=dict(selected=sel,expected_mask=route,physical_presets=order,prefix_enabled=prefix_on,
       measured_spans=len(measure),mode3_completed=len(mode3),prefix_ticks=[x['ticks'][0] for x in mode3],
       worker_alive=True,worker_gave_up=0,midi_observed_ms=midi_observed_ms,
       active_edge_first_failed_tick=next((x['scheduled_tick'] for x in play_edges if x['seq']==score['dma_first_failed_edge']),None),
       **score,peak_us=u32('x0x_dbg',8),guard=u32('eng_guard_count'),xruns=u32('audio_xruns'),
       arm_tick=arms[3]['tick'],boot_epochs=arms[:3],boot_edges=old,raw_dma_sha256=sha(original),
       selector_tick=setup,route_counts=picked,trace_sha256=sha(p/'route.trace'),pcm_sha256=sha(p/'pcm.raw'),
       ram_sha256=sha(p/'ram'),package_sha256=sha(p/'run.fwsc'),flash_sha256=sha(p/'flash.bin'),midi=midi)
print(json.dumps(r,indent=2))
