"""Measure private 808 render completion, 909 wait and ordered mix separately."""
from pathlib import Path
import ast, json, statistics, sys
symbols, run = map(Path, sys.argv[1:])
rows = [line.split() for line in symbols.read_text().splitlines()]
names = [n for a,w,n in rows]; key = {int(a,16):n for a,w,n in rows}
with open(run/"dma.jsonl") as stream: hz=json.loads(next(stream))["hz"]
slabs=[]; current=None; late=[]
needed={'J1','J2','R8','M8','end8','A_mix','mask','frames'}
def us(t):return t*1e6/hz
with open(run/"run.log") as stream:
    for line in stream:
        if not line.startswith("dnbox-stage "):continue
        _,tick,addr,_,vals=line.split(None,4)
        t=int(tick); a=int(addr,16); n=key.get(a); v=dict(zip(names,ast.literal_eval(vals),strict=True))
        if n=="eng_job_arg":
            if current:slabs.append(current)
            arg=v[n]
            current={"start":t,"frames":arg&255 or 256}
        if current:
            if n=="eng_stage" and v[n] in (1,2,3):
                current[{1:"J1",2:"J2",3:"A_mix"}[v[n]]]=t
            if n=="eng_c1_mask":current["mask"]=v[n]
            if n=="eng_808_diag_phase" and 1<=v[n]<=3:
                current[("R8","M8","end8")[v[n]-1]]=t
            if n=="bass_B" and v[n]:current["B_return"]=t
        if n=="last_us":
            if current:slabs.append(current)
            if (4600<=us(t)/1000<8350 and v[n]>=11605.333
                    and sum(s["frames"] for s in slabs)==512
                    and all(s["mask"]==10 and needed<=s.keys() for s in slabs)):
                spans=[]
                for s in slabs:
                    assert s["R8"]<=s["M8"]<=s["end8"]<=s["J2"]
                    spans.append({"frames":s["frames"],
                        "R8_after_909_us":round(us(s["R8"]-s["J1"]),2),
                        "wait_us":round(us(s["M8"]-s["R8"]),2),
                        "mix_us":round(us(s["end8"]-s["M8"]),2),
                        "B_return_after_A_mix_us":round(us(s["B_return"]-s["A_mix"]),2) if "B_return" in s else None})
                late.append((v[n],spans))
            slabs=[];current=None
assert late
span_rows=[s for _,cb in late for s in cb if s["frames"]>=128]
worst=max(late,key=lambda r:r[0])
stats={key:(min(v),statistics.median(v),max(v)) for key in ("R8_after_909_us","wait_us","mix_us")
       if (v:=[s[key] for s in span_rows])}
out={"callbacks":len(late),"long_spans":len(span_rows),"stats_min_median_max":stats,"worst":worst,
     "optimistic_peak_removal_from_releasing_B_at_R8_us":max(sum(s["wait_us"]+s["mix_us"] for s in c) for _,c in late),
     "worst_remaining_us_if_all_wait_and_mix_intervals_were_free":max(t-sum(s["wait_us"]+s["mix_us"] for s in c) for t,c in late)}
print(json.dumps(out,indent=2))
