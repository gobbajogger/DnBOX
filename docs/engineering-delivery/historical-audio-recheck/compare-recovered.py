from pathlib import Path
import math, json, re, sys, struct
before,after=map(Path,sys.argv[1:3])
def read(r,id):
    p=r/id
    score=json.loads((r/(id+'.json')).read_text())
    stage=(r/(id+'.stage')).read_text().split()
    log=(p/'run.log').read_text()
    msgs=[(int(t),v.strip()) for t,v in re.findall(r'\[ *(\d+) ms\] usb out: *(.*)',log)]
    start=re.findall(r'\[ *(\d+) ms\] usb in: *fa',log)
    assert len(start)==1
    hz=2880000000
    e0=9100*hz//1000
    raw=[json.loads(l) for l in (p/'dma.jsonl').read_text().splitlines()]
    e=[x['seq'] for x in raw if x['event']=='dma_edge' and e0<=x['scheduled_tick']]
    fail=set(score['failed_edges'])
    return p,score,stage,msgs,start,e,fail
out={}
for order in ('867-900','900-867'):
    a,b=[read(r,'2-'+order) for r in (before,after)]
    p,ascore,stage,msgs,start,ae,af=a
    q,bscore,other,v,s,be,bf=b
    assert stage[:6]==other[:6] and [m for _,m in msgs]==[m for _,m in v] and len(msgs)==12
    delta=bscore['arm_tick']-ascore['arm_tick']
    row={'control':ascore,'candidate':bscore,'arm_delta_ticks':delta,'same_transport_midi_start_ms':start==s,
         'midi_dispatch_ms_shifts':[j-i for (i,_),(j,_) in zip(msgs,v)],'control_transport_start_ms':start,'candidate_transport_start_ms':s,
         'active_dma_from_9100ms':[{'scored':len(ed),'failed':sum(i in bad for i in ed)} for ed,bad in ((ae,af),(be,bf))],
         'full_pcm_equal':ascore['pcm_sha256']==bscore['pcm_sha256']}
    if delta==0 and ae==be:
        row['physical_edges_only']={'new':sorted(bf-af),'recovered':sorted(af-bf)}
    out[order]=row
print(json.dumps(out,indent=2))
