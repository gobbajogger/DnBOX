#!/usr/bin/env python3
"""Attribute stock firmware render spans using existing RAM publications only."""
import ast, json, statistics, sys
from pathlib import Path
symfile, folder = map(Path, sys.argv[1:]); syms = [line.split() for line in symfile.read_text().splitlines()]
at = {int(address,16): name for address, _, name in syms}
names = [name for _, _, name in syms]
with (folder / "dma.jsonl").open() as f:
    hz = json.loads(next(f))["hz"]
def us(x): return x*1000000/hz

scene = []
spans = []
s = None
def finish_span():
    if s is not None and s["frames"]==256 and all(k in s for k in ("j0","j1","j2","j3","j4","mask","fxstart","fxend")):
        spans.append(s)
    else:
        spans.append(None)

with (folder / "run.log").open() as f:
    for l in f:
        if not l.startswith("dnbox-stage "): continue
        _,tick,addr,_,raw=l.split(None,4); t=int(tick); a=int(addr,16)
        vals=ast.literal_eval(raw); assert len(vals)==len(at)
        v=dict(zip(names,vals))
        key=at.get(a)
        if key=="eng_job_arg":
            if s is not None: finish_span()
            s={"begin": t, "frames":v["eng_job_arg"]&255 or 256,"offset":(v["eng_job_arg"]>>20)&255}
        if s is not None:
            if key=="eng_stage" and 0<=v[key]<=4:
                s["j"+str(v[key])]=t
            if key=="eng_c1_mask": s["mask"]=v[key]
            if key=="eng_808_body" and v[key] and "body" not in s: s["body"]=t
            if key=="eng_c1_next": s.setdefault("next",[]).append((t,v[key]))
            if key in ("bass_A","bass_B") and v[key] and key not in s:
                s[key]=t
            if key=="eng_fx_done":
                if v[key]==0: s["fxstart"]=t
                elif v[key] == v["eng_fx_n"]: s["fxend"]=t
        if key=="last_us":
            if s is not None: finish_span()
            ms = t*1000/hz
            if 4600<=ms<8350 and len(spans)==2 and None not in spans:
                scene.append({"tick":t,"measured_us":v["last_us"],"halves":v["completed_halves"],
                              "xruns":v["audio_xruns"],"spans":spans})
            spans=[]
            s=None

if not scene: raise SystemExit("No two-span held callbacks observed")
def span_report(s):
    cur=s["begin"]; phases={}
    for k in ("j0","j1","j2","j3","j4","fxstart","fxend"):
        assert s[k]>=cur,(k,s)
        phases[k]=round(us(s[k]-cur),1); cur=s[k]
    return {"core1_mask":s["mask"],"us_since_previous_anchor":phases,
            "peer_cursor_us_from_span_start":[[round(us(t-s["begin"]),1),j] for t,j in s.get("next",[])],
            "synthA_ready_vs_909_us":round(us(s["bass_A"]-s["j1"]),1) if "bass_A" in s else None,
            "synthB_ready_vs_808_us":round(us(s["bass_B"]-s["j2"]),1) if "bass_B" in s else None,
            "synthA_ready_vs_808_us":round(us(s["bass_A"]-s["j2"]),1) if "bass_A" in s else None,
            "synthB_ready_vs_Amix_us":round(us(s["bass_B"]-s["j3"]),1) if "bass_B" in s else None}
def row(r):
    s=r["spans"]
    return {"clock_ms":round(r["tick"]*1000/hz,3),"measured_us":r["measured_us"],
            "tail_gap_to_next_span_us":round(us(s[1]["begin"]-s[0]["fxend"]),1),
            "spans":[span_report(a) for a in s]}
late=[r for r in scene if r["measured_us"]>=11605.333]
stat={"callbacks":len(scene),"over_physical_period":len(late),"masks_first_second":[sorted(set(r["spans"][i]["mask"] for r in late)) for i in range(2)],
      "median_measured_us":statistics.median(r["measured_us"] for r in scene),
      "worst":[row(r) for r in sorted(scene,key=lambda r:r["measured_us"],reverse=True)[:5]]}
for index in (0,1):
    pop={}
    for mask in sorted({r["spans"][index]["mask"] for r in late}):
        rows=[span_report(r["spans"][index]) for r in late if r["spans"][index]["mask"]==mask]
        row={"spans":len(rows)}
        for k in ("synthA_ready_vs_909_us","synthA_ready_vs_808_us","synthB_ready_vs_808_us","synthB_ready_vs_Amix_us"):
            data=[r[k] for r in rows if r[k] is not None]
            if data:
                row[k]={"min":min(data),"median":round(statistics.median(data),1),"max":max(data),"samples":len(data)}
        pop[mask]=row
    stat.setdefault("late_readiness_by_mask",[]).append(pop)
for k in ("j0","j1","j2","j3","j4","fxstart","fxend"):
    vs=[sum(span_report(a)["us_since_previous_anchor"][k] for a in r["spans"]) for r in late]
    if vs: stat.setdefault("late_median_us_across_two_spans",{})[k]=round(statistics.median(vs),1)
def ideal_gap(r):
    return sum(us(s["j4"]-s["j3"]) for s in r["spans"])
def second_arrival(r):
    return sum(max(0.0,us(s["bass_B"]-s["j3"])) for s in r["spans"])
if late and all("bass_B" in s for r in late for s in r["spans"]):
    # Per-callback counterfactual, not a sum of peaks from different callbacks.
    for name,cut in (("if_B_returned_before_A_mix",second_arrival),
                     ("if_every_A_to_B_mix_interval_were_free",ideal_gap),
                     ("if_B_intervals_and_first_FX_tail_were_free",
                      lambda r: ideal_gap(r)+us(r["spans"][0]["fxend"]-r["spans"][0]["fxstart"]))):
        delays=[cut(r) for r in late]
        rest=[r["measured_us"]-d for r,d in zip(late,delays)]
        stat[name]={"max_us_removed":round(max(delays),1),"worst_residual_us":round(max(rest),1),
                    "above_physical":sum(v>=11605.333 for v in rest),"above_target":sum(v>10809 for v in rest)}
print(json.dumps(stat,indent=2))

