#!/usr/bin/env python3
"""Compare exact native workload pairs. Never emits release approval."""
import argparse, hashlib, importlib.util, json, re
from pathlib import Path
from provenance import validate as validate_callback_provenance

HALF=2048
METRICS=("dma_failed_edge_count","guard_activations","firmware_xruns","peak_us")
COHORT=("p827-chi","p827-chi-long-phase5","p827-827-idle-b",
        "held-827-827","held-827-827-long-phase5","arp-900-900","arp-35-38",
        "p627-wet-827-directpair","p827-627-wet-directpair",
        "p655-460-directpair","p460-655-directpair",
        "p656-627-directpair","p627-656-directpair",
        "p656-627-directpair-long-phase5","p627-656-directpair-long-phase5",
        "held-657-900","held-900-657","held-657-900-long-phase5","held-867-900")

def insist(cond,msg):
    if not cond: raise ValueError(msg)

def sha(path):
    with Path(path).open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()

def integer(obj,k,lo=0):
    v=obj.get(k)
    insist(type(v) is int and v>=lo,f"invalid/missing {k}")
    return v

def compare_rows(a,b):
    return [k for k in METRICS if integer(b,k)>integer(a,k)]

def dma_edge_delta(left,right):
    """Return sorted physical failure-set changes for an already aligned pair."""
    a,b=(set(x["score"]["failed_edges"]) for x in (left,right))
    return sorted(b-a),sorted(a-b)

def compare_pcm(a,b,halves):
    if halves==0:return "unavailable"
    n=halves*HALF
    insist(halves>=0 and min(a.stat().st_size,b.stat().st_size)>=n,"missing PCM")
    different=False
    with a.open("rb") as l,b.open("rb") as r:
        while n:
            sz=min(n,64*HALF)
            different |= l.read(sz)!=r.read(sz)
            n-=sz
    return "different" if different else "equal"

def load(path):
    return json.loads(Path(path).read_text())

def bound(paths,which,pins):
    path=Path(paths[which])
    insist(sha(path)==pins.get(which+"_sha256"), f"unbound {which} artifact")
    return path

def rows_index(rows):
    out={}
    for r in rows:
        k=(r["case"],r["model"])
        insist(k not in out,"duplicate comparison row")
        out[k]=r
    return out

def assess(variant,want,side,pins,geometry,scorer):
    r=variant["receipt"]; paths=variant["artifacts"]
    for k in ("case","model","duration_ms","phase_ms"):
        insist(r.get(k)==want[k],f"mismatched {k}")
    insist(r.get("programs")==want["programs"],"unverified lane order")
    insist(r.get("fixture_sha256")==pins["fixtures"][want["case"]],"different workload fixture")
    insist(r.get("runner_sha256")==pins["runner_sha256"],"different strict runner")
    insist(r.get("build_recipe_sha256")==pins["build_recipe_sha256"][want["model"]],
           "different toolchain/build recipe")
    insist(r.get("elf_sha256")==pins["elf_by_side"][side][want["model"]],"wrong board image")
    insist(r.get("load_verified") is True,"native load unverified")
    path={k:bound(paths,k,variant["artifact_pins"]) for k in
          ("pcm","dma","events","callbacks","layout","state","elf","fixture","runner")}
    insist(sha(path["elf"])==r["elf_sha256"],"wrong actual ELF")
    insist(r.get("state_schema_sha256")==pins["state_schema_sha256"],"unapproved canonical DSP state")
    for k in ("elf_sha256","state_schema_sha256"):
        insist(isinstance(r.get(k),str) and re.fullmatch("[a-f0-9]{64}",r[k]),f"invalid {k}")
    trace=[json.loads(l) for l in path["dma"].read_text().splitlines()]
    pcm_halves=geometry(trace,path["pcm"].stat().st_size,want["duration_ms"])
    score=scorer(path["dma"],integer(r,"abuf_address",1),pcm_halves,include_failed_edges=True)
    for k in ("dma_failed_edge_count","dma_scored_halves","dma_refill_verified"):
        insist(r.get(k)==score[k] and type(r.get(k)) is type(score[k]),f"receipt/scorer disagree: {k}")
    insist(score["dma_scored_halves"]>=want["min_dma_scored_halves"],"insufficient strict DMA witness")
    e=load(path["events"])
    insist(e.get("schema_sha256")==pins["events_schema_sha256"]
           and e.get("source_sha256")==pins["observer_source_sha256"],"unapproved event semantics")
    insist(e.get("complete") is True and e.get("case")==want["case"]
           and e.get("model")==want["model"] and e.get("fixture_sha256")==r["fixture_sha256"],
           "unbound event transcript")
    events=e.get("events")
    if not isinstance(events,list): raise ValueError("event transcript missing")
    previous=-1
    for event in events:
        sample=integer(event,"sample")
        insist(previous<=sample<pcm_halves*512,"nonmonotone or out-of-range native presentation event")
        previous=sample
    # Required positive events prevent empty/no-op driver output from qualifying.
    families=pins["required_event_kinds"][want["case"]]
    insist(bool(families) and set(families)<={ev.get("kind") for ev in events},"missing native event families")
    timing=load(path["callbacks"])
    insist(timing.get("schema_sha256")==pins["callback_schema_sha256"]
           and timing.get("source_sha256")==pins["observer_source_sha256"],"unapproved callback instrumentation")
    cb=validate_callback_provenance(timing,path,{
        "elf_sha256":r["elf_sha256"],"fixture_sha256":r["fixture_sha256"],
        "runner_sha256":r["runner_sha256"],
        "dma_sha256":variant["artifact_pins"]["dma_sha256"],
        "pcm_sha256":variant["artifact_pins"]["pcm_sha256"],
        },failed_edges=set(score["failed_edges"]))
    insist([x.get("edge") for x in cb]==list(range(3,pcm_halves+1)),"missing exact callback coverage")
    insist(all(type(x.get("edge")) is int for x in cb),"noninteger callback edge")
    vals=[integer(x,"render_us",1) for x in cb]
    for k in METRICS[1:3]:
        insist(sum(integer(x,k) for x in cb)==integer(r,k),"callback guard/XRUN counters do not bind receipt")
    insist(max(vals)==integer(r,"peak_us",1),"callback peak does not bind receipt")
    lay=load(path["layout"])
    insist(lay.get("elf_sha256")==r["elf_sha256"] and lay.get("audit_pass") is True
           and lay.get("audit_source_sha256")==pins["layout_source_sha256"],"unapproved layout audit")
    insist(integer(lay,"audio_queue_bytes")==0 and integer(lay,"dma_bank_bytes")==4096
           and integer(lay,"dma_frames")==512 and integer(lay,"delay_ring_bytes")==158400,
           "changed playback queue/geometry/delay capacity")
    insist(integer(lay,"abuf_address",1)==r["abuf_address"],"scored DMA does not match audited ELF abuf")
    insist(integer(lay,"pool_margin_bytes")>=512,"below protected pool")
    integer(lay,"xip_free_bytes")
    for k,v in pins["minimum_reserve"].items():
        insist(integer(lay,k)>=v,f"below reserve: {k}")
    end=[i for i in score["failed_edges"]]
    insist(len(end)==len(set(end))==score["dma_failed_edge_count"] and
           all(type(x) is int and 0<=x<=pcm_halves for x in end), "invalid scored DMA edge set")
    end.extend(x["edge"] for x in cb if x["guard_activations"] or x["firmware_xruns"])
    return dict(receipt=r, score=score, path=path, events=events, values=vals,
                first_failure=min(end) if end else None, lay=lay, pcm_halves=pcm_halves,
                arm_tick=trace[1]["tick"], callback_faults={k:[x[k] for x in cb] for k in METRICS[1:3]})

def evaluate(manifest,pins,left,right,geometry,score_fn,cohort=COHORT,load_audit=None):
    valid=rows_index(manifest); a=rows_index(left);b=rows_index(right)
    expected={(case,m) for case in cohort for m in ("pro","elite")}
    insist(expected<=valid.keys(),"required cohort missing from manifest")
    insist(a.keys()==b.keys()==expected,"missing or extra matched cohort row")
    for m in ("elite","pro"):
        insist(pins["elf_by_side"]["baseline"][m] != pins["elf_by_side"]["candidate"][m],
               "comparison must use distinct pinned image")
    outcome=[]
    for key in sorted(expected):
        if load_audit is not None:
            for side_row in (a[key],b[key]):
                row=side_row["receipt"]; want=valid[key]
                profile=want.get("load_profile",load_audit.LOAD_CASES.get(key[0]))
                if profile:
                    project=load_audit.WET_PAIR_CASES.get(key[0],(None,None))[1]
                    insist(load_audit.profiled_load_ok(row.get("load_evidence"),profile,want["programs"],project),
                           f"typed case-specific load failed: {key}")
        pa=assess(a[key],valid[key],"baseline",pins,geometry,score_fn)
        pb=assess(b[key],valid[key],"candidate",pins,geometry,score_fn)
        insist(pa["pcm_halves"]==pb["pcm_halves"] and pa["arm_tick"]==pb["arm_tick"],
               "incommensurate physical presentation interval")
        bad=compare_rows(pa["receipt"],pb["receipt"])
        newly_failed,recovered=dma_edge_delta(pa,pb)
        if newly_failed:bad.append("newly failed DMA edge")
        shifted={k:[i for i,(x,y) in enumerate(zip(pa["callback_faults"][k],pb["callback_faults"][k],strict=True),3) if y>x] for k in METRICS[1:3]}
        if shifted["guard_activations"]:bad.append("new or worse callback guard")
        if shifted["firmware_xruns"]:bad.append("new or worse callback XRUN")
        regr=sum(y>x for x,y in zip(pa["values"],pb["values"],strict=True))
        if regr:bad.append("individual callback slower")
        if pa["events"]!=pb["events"]:bad.append("events/presentation samples differ")
        faults=[p["first_failure"] for p in (pa,pb) if p["first_failure"] is not None]
        if faults:
            # Leave an additional edge of guard between PCM and a failed worked bank.
            n=max(0,min(min(faults)-2,pa["pcm_halves"]))
            pcm=compare_pcm(pa["path"]["pcm"],pb["path"]["pcm"],n)
            if pcm!="equal":bad.append("diagnostic clean-prefix unavailable or differs")
            meaning="diagnostic-prefix-only"
        else:
            n=pa["pcm_halves"]
            pcm=compare_pcm(pa["path"]["pcm"],pb["path"]["pcm"],n)
            meaning="full-clean"
            if pcm!="equal":bad.append("full PCM differs")
            if sha(pa["path"]["state"])!=sha(pb["path"]["state"]):bad.append("canonical state differs")
        if any(pa["lay"][k]!=pb["lay"][k] for k in ("dma_bank_bytes","dma_frames","audio_queue_bytes")):
            bad.append("added audio latency")
        outcome.append(dict(case=key[0],model=key[1],disposition=meaning,
            pcm=pcm,compared_halves=n,regressed_callback_count=regr,problems=bad,
            newly_failed_dma_edges=newly_failed,recovered_dma_edges=recovered,
            newly_worse_callback_faults=shifted,
            baseline={k:pa["receipt"][k] for k in METRICS},candidate={k:pb["receipt"][k] for k in METRICS}))
    return dict(release_approval=False,
        mode="comparison-only: existing strict release+native parity gate still required",
        worst_baseline_us=max(x["baseline"]["peak_us"] for x in outcome),
        worst_candidate_us=max(x["candidate"]["peak_us"] for x in outcome),
        no_observed_regression=all(not x["problems"] for x in outcome),
        exact_clean_all=all(x["disposition"]=="full-clean" and not x["problems"] for x in outcome),
        rows=outcome)

def module(path):
    spec=importlib.util.spec_from_file_location(Path(path).stem,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("manifest","pins","baseline","candidate","strict_witness","scorer","release_audit"):
        ap.add_argument(name,type=Path)
    a=ap.parse_args()
    try:
        pins=load(a.pins)
        for k in ("manifest","strict_witness","scorer","release_audit"):
            insist(sha(getattr(a,k))==pins[k+"_sha256"],f"wrong pinned {k}")
        results=evaluate(load(a.manifest),pins,load(a.baseline),load(a.candidate),
                        module(a.strict_witness).strict_geometry,module(a.scorer).score_dma_trace,
                        load_audit=module(a.release_audit))
    except (OSError,ValueError,KeyError,TypeError,AssertionError) as err:
        ap.exit(2,f"incomplete or invalid comparison: {err}\n")
    print(json.dumps(results,sort_keys=True,indent=2))
    raise SystemExit(not results["no_observed_regression"])
if __name__=="__main__":main()
