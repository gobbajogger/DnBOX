#!/usr/bin/env python3
"""Read explicit phase returns, not duration sums."""
import json
from pathlib import Path
from statistics import median
import sys

T=2880
rows=[]
for x in json.loads(Path(sys.argv[1]).read_text())["qualified"]:
    if x["B_publish_vs_deadline_us"][1]>=0:
        continue
    deadline=x["deadline_tick"]
    enter=max(x["convert"],key=lambda c:c[3][0])[3][0]
    # readback rounded B upper by <1.5 ticks; move one more US to be
    # conservative when selecting wholly post-B spans.
    bhi=deadline+round(x["B_publish_vs_deadline_us"][1]*T)+2
    spans=[z for z in x["function_spans"] if z[2][0]>=bhi and z[3][1]<=enter]
    fx=[z for z in spans if z[0]=="FX"]
    mst=[z for z in spans if z[0]=="master"]
    if not fx or not mst:
        continue
    flo=max(z[3][0] for z in fx)
    fhi=max(z[3][1] for z in fx)
    mhi=max(z[3][1] for z in mst)
    rows.append((flo-deadline,fhi-deadline,mhi-deadline,mhi-fhi,mhi-flo,enter-mhi))
d=dict(n=len(rows),fx_definitely_late=sum(r[0]>0 for r in rows),
       fx_definitely_early=sum(r[1]<0 for r in rows),
       fx_straddles=sum(r[0]<=0<=r[1] for r in rows),
       master_late=sum(r[2]>0 for r in rows))
m=[round(median(r[i] for r in rows)/T,3) for i in range(6)]
d.update(fx_return_vs_deadline_median_us=m[:2],
         master_return_vs_deadline_median_us=m[2],
         master_after_fx_median_us=m[3:5],
         convert_entry_after_master_median_us=m[5])
print(json.dumps(d,indent=2))
