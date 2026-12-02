"""Find the absolute-peak stock callback, including event-sliced spans."""
import ast, json, sys
from pathlib import Path
symbols, run = map(Path, sys.argv[1:])
rows = [line.split() for line in symbols.read_text().splitlines()]
names = [n for a,w,n in rows]; key = {int(a,16):n for a,w,n in rows}
with open(run/"dma.jsonl") as stream: hz=json.loads(next(stream))["hz"]
slabs=[]; current=None; best=None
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
            if n=="eng_stage" and 0<=v[n]<=4:current["mix"+str(v[n])]=t
            if n=="eng_c1_mask":current["peer_mask"]=v[n]
            if n in ("bass_A","bass_B") and v[n] and n not in current:current[n]=t
            if n=="eng_fx_done":
                if v[n]==0: current["tail_start"]=t
                elif v[n]==v["eng_fx_n"]:current["tail_end"]=t
        if n=="last_us":
            if current:slabs.append(current)
            if 4600<=us(t)/1000<8350 and sum(s["frames"] for s in slabs)==512:
                if best is None or v[n]>best["render_us"]:
                    best={"render_us":v[n],"completed_ms":round(us(t)/1000,3),"spans":slabs}
            slabs=[];current=None
if best is None:raise SystemExit("absolute peak callback not captured")
print(json.dumps(best,indent=2))
for span in best["spans"]:
    report=dict(frames=span["frames"], mask=span.get("peer_mask"))
    for left,right,name in (("mix1","bass_A","A_after_909"),("mix2","bass_B","B_after_808"),
                            ("mix3","bass_B","B_vs_A_mix"),("tail_start","tail_end","tail")):
        if left in span and right in span:report[name]=round(us(span[right]-span[left]),1)
    print(report)
