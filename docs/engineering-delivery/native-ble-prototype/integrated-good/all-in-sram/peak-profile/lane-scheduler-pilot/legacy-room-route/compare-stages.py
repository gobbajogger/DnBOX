"""Measure registered mix order and elapsed spans, not per-core CPU utilization."""
from pathlib import Path
from statistics import median
import json,sys
def parse(p,mask):
    symbols={a[-1]:int(a[0],16) for l in (p/'symbols').read_text().splitlines() if len(a:=l.split())==3}
    watch={symbols[k]:k for k in ('eng_job_arg','eng_stage','eng_c1_mask','eng_c1_next')}
    spans=[]
    for ln in (p/'route.trace').read_text().splitlines():
        t,a,w,v=ln.split()
        t=int(t); kind=watch[int(a,16)]; v=int(v,16)
        if kind=='eng_job_arg':
            spans.append({'arg':v,'start':t,'stages':[],'mask':[],'cursor':[]})
        if not spans:
            continue
        row=spans[-1]
        if kind=='eng_stage':
            row['stages'].append((v,t))
        if kind=='eng_c1_mask':
            row['mask'].append(v)
        if kind=='eng_c1_next':
            row['cursor'].append((v,t))
    spans=[s for s in spans if s['start']>=2880000000*940//100 and s['mask']==[mask]]
    done=[s for s in spans if [v for v,_ in s['stages']]==[0,1,2,3,4]]
    assert done==spans or (done==spans[:-1] and [v for v,_ in spans[-1]["stages"]] == list(range(len(spans[-1]["stages"])))), (len(done),len(spans))
    return done
def dt(s,a,b):
    return s['stages'][b][1]-s['stages'][a][1]
d=Path(sys.argv[1])
for order in sys.argv[2:]:
    a,b=[parse(d/f'{s}-{order}',m) for s,m in ((1,6),(2,10))]
    a,b=[rows[:min(len(a),len(b))] for rows in (a,b)]
    assert len(a)>=100
    assert [s['arg'] for s in a]==[s['arg'] for s in b]
    vals={}
    for i,j in [(0,1),(1,2),(2,3),(3,4),(0,4)]:
        aa=[dt(s,i,j)/2880 for s in a]
        bb=[dt(s,i,j)/2880 for s in b]
        df=[y-x for x,y in zip(aa,bb)]
        vals[f'{i}->{j}']={'A_median_us':round(median(aa),2),'B_median_us':round(median(bb),2),
            'B_minus_A_median_us':round(median(df),2),'B_minus_A_range_us':[round(min(df),2),round(max(df),2)]}
    print(json.dumps({order:{'spans':len(a),'elapsed_intervals':vals}},indent=2))
