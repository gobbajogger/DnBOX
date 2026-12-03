#!/usr/bin/env python3
"""Compare logical callback windows against independent DMA witnesses."""
import argparse
import gzip
import hashlib
import json
from collections import defaultdict
from pathlib import Path

SCHEMA = "dnbox-logical-onset/v1"

def raw(path):
    return gzip.open(path, "rb").read() if str(path).endswith(".gz") else Path(path).read_bytes()

def witness(path):
    data = raw(path)
    if not data.endswith(b"\n"):
        raise ValueError("truncated DMA witness")
    rows = [json.loads(x) for x in data.splitlines()]
    if [x.get("event") for x in rows] != ["dma_witness","dma_epoch"]+["dma_edge"]*(len(rows)-3)+["dma_end"]:
        raise ValueError("invalid schema-1 DMA witness record order")
    def one(k):
        items = [x for x in rows if x.get("event") == k]
        if len(items) != 1:
            raise ValueError(f"expected one {k}, got {len(items)}")
        return items[0]
    meta, epoch, end = map(one, ("dma_witness", "dma_epoch", "dma_end"))
    es = [x for x in rows if x.get("event") == "dma_edge"]
    if (len(es)<3 or meta["schema"] != 1 or meta["clock_unit"] != "emulator_tick"
            or meta["cycle_ticks"] not in (8,16) or meta["hz"] != meta["cycle_ticks"]*360_000_000 or meta["bank_bytes"] != 4096 or epoch["reason"] != "arm"
            or not epoch["enabled"] or not epoch["geometry_ok"] or epoch["trace_gap"]
            or epoch["address"] != meta["abuf_address"] or epoch["words"] != 1024
            or epoch["prior_active_write"] or end["trace_gap"] or end["epoch"] != epoch["epoch"]):
        raise ValueError("bad independent DMA epoch/geometry")
    period = es[0]["scheduled_tick"] - epoch["tick"]
    if period <= 0 or period * 24_000_000 != meta["hz"] * 512 * 544:
        raise ValueError("unexpected direct DMA period")
    if end["edges"] != len(es) or end["last_seq"] != len(es) or not (
        es[-1]["observed_tick"] <= end["tick"] < end["next_scheduled_tick"]
        == epoch["tick"] + (len(es) + 1) * period
    ):
        raise ValueError("DMA footer/count/cadence mismatch")
    if end["active_half"] != es[-1]["active_half"]:
        raise ValueError("DMA footer doesn't identify last active bank")
    info = {}
    initial_modified = False
    for i, e in enumerate(es, 1):
        active = i % 2
        if (e["seq"] != i or e["epoch"] != epoch["epoch"] or e["scheduled_tick"] != epoch["tick"] + i*period
                or e["observed_tick"] < e["scheduled_tick"] or e["retired_half"] != 1-active
                or e["active_half"] != active or e["active_address"] != epoch["address"] + active*4096
                or e["bank_bytes"] != 4096 or not e["geometry_ok"] or e["trace_gap"]
                or not e["active_fingerprint"] or not e["retired_fingerprint"]
                or e["priming"] != (i<=2) or (i>1 and e["observed_tick"]<es[i-2]["observed_tick"])
                or not 0 <= e["covered_bytes"] <= 4096 or e["covered_bytes"] % 4):
            raise ValueError(f"bad DMA cadence or geometry at edge {i}")
        first, last = e["first_write_tick"], e["last_write_tick"]
        if (e["covered_bytes"] and (first is None or last is None or not (es[i-2]["observed_tick"] if i>1 else epoch["tick"])<=first<=last<=e["observed_tick"])) or (
            not e["covered_bytes"] and (first is not None or last is not None)
        ):
            raise ValueError(f"DMA coverage/timestamp mismatch at edge {i}")
        causes = []
        if not e["priming"] and e["covered_bytes"] < 4096: causes.append("incomplete")
        if not e["priming"] and last is not None and last >= e["scheduled_tick"]: causes.append("late")
        if e["retired_active_write"] or (i>1 and e["retired_fingerprint"]!=es[i-2]["active_fingerprint"]):
            if i>1: info[i-1]["causes"].append("active_bank_modified_when_playing")
            else: initial_modified=True
        fields = ("retired_active_write","seq", "scheduled_tick", "observed_tick", "covered_bytes", "first_write_tick",
                  "last_write_tick", "retired_half", "retired_fingerprint", "priming")
        info[i] = {**{k:e[k] for k in fields}, "failed":None if e["priming"] else bool(causes),
                   "causes":causes}
    if end["active_write"] or end["active_fingerprint"]!=es[-1]["active_fingerprint"]:
        info[len(es)]["causes"].append("active_bank_modified_when_playing")
    for e in info.values():
        e["failed"] = bool(e["causes"]) if not e["priming"] or e["causes"] else None
    failed_edges = ([0] if initial_modified else [])+[k for k,e in info.items() if e["failed"]]
    return dict(arm=epoch["tick"], hz=meta["hz"], period=period, edges=info, failed_edges=failed_edges,
                trace_sha256=hashlib.sha256(data).hexdigest())

def analyse_run(run, dma):
    if run.get("schema") != SCHEMA:
        raise ValueError("unknown logical input schema")
    if not all(run.get(k) for k in ("workload", "cursor_domain", "signature_scheme", "capture_scope")):
        raise ValueError("missing workload/cursor/signature/capture provenance")
    if run.get("dma_sha256") != dma["trace_sha256"]:
        raise ValueError("logical input not bound to the independent DMA witness")
    rows = []
    ids = set()
    for cb in run["callbacks"]:
        cid = cb["id"]
        if cid in ids: raise ValueError(f"duplicate observation id {cid!r}")
        ids.add(cid)
        op, end = cb["open_tick"], cb["close_tick"]
        problems, spans = list(cb.get("issues", [])), cb["spans"]
        if not spans:
            problems.append("missing_stage0")
        valid_geom = True
        prev = None
        for s in spans:
            cursor, n = s["cursor"], s["frames"]
            if type(cursor) is not int or cursor < 0 or type(n) is not int or not 1 <= n <= 256:
                raise ValueError(f"malformed logical cursor/length in {cid}")
            if prev is not None and prev != cursor:
                problems.append("logical_span_gap_or_overlap")
                valid_geom = False
            prev = cursor+n
            if s.get("mask") is None: problems.append("missing_mask")
            if not s.get("signatures"): problems.append("missing_state_signature")
            if s.get("stage4_tick") is None: problems.append("missing_stage4")
            if s.get("stage0_tick") is None: problems.append("missing_stage0_tick")
        if op is None: problems.append("missing_open")
        if end is None: problems.append("missing_close")
        if spans and sum(s["frames"] for s in spans) != run.get("callback_frames",512):
            problems.append("partial_callback_frame_coverage")
        ticks = [s.get(k) for s in spans for k in ("stage0_tick","stage4_tick")]
        emit = cb.get("emit_ticks")
        if emit is None or len(emit) != run.get("expected_emits",2): problems.append("partial_emit_observation")
        if all(t is not None for t in [op, *ticks, end]):
            if [op, *ticks, end] != sorted([op,*ticks,end]) or (
                emit and (emit != sorted(emit) or emit[0] < op or emit[-1] > end)
            ):
                problems.append("nonmonotonic_stage_clock")
        sr = None if op is None else (op-dma["arm"])//dma["period"]
        attempt = None if sr is None else sr+1
        terminal = None if end is None else (end-dma["arm"])//dma["period"]
        first = dma["edges"].get(attempt)
        if attempt is not None and first is None: problems.append("attempted_edge_outside_witness")
        physical = {"starting_edge":sr, "attempted_edge":attempt, "attempt_witness":first,
                    "lease_phase_ticks":None if op is None else (op-dma["arm"])%dma["period"],
                    "crossed_edges":None if terminal is None or sr is None else [
                        dma["edges"].get(x, {"seq":x,"witness_missing":True})
                        for x in range(attempt, min(terminal,len(dma["edges"])+1)+1)]}
        rows.append(dict(id=cid, issues=sorted(set(problems)), spans=spans, open_tick=op,close_tick=end,
                         emit_ticks=emit, physical=physical, valid_geom=valid_geom))
    return rows

def compare(left, right, a, b, drift_us=50):
    for k in ("workload","cursor_domain","signature_scheme","callback_frames","expected_emits","capture_scope"):
        if left.get(k) != right.get(k): raise ValueError(f"incomparable run metadata: {k}")
    if (a["hz"],a["period"]) != (b["hz"],b["period"]):
        raise ValueError("incomparable DMA clocks")
    l,r = analyse_run(left,a), analyse_run(right,b)
    ix = []
    for rows in (l,r):
        d = defaultdict(list)
        for row in rows:
            if row["spans"]: d[row["spans"][0]["cursor"]].append(row)
        ix.append(d)
    out = []
    def view(row):
        return {k:row[k] for k in ("id","issues","spans","physical")}

    for cur in sorted(set(ix[0]) | set(ix[1])):
        u,v = (i.get(cur,[]) for i in ix)
        rec = dict(cursor=cur,left=[view(z) for z in u],right=[view(z) for z in v])
        if len(u)>1 or len(v)>1:
            rec["status"]="ambiguous_repeated_cursor"
        elif not u or not v:
            present = (u or v)[0]
            others = r if u else l
            end = max(s["cursor"]+s["frames"] for s in present["spans"])
            end_of = lambda s: s["cursor"]+s["frames"]
            overlap = [z["id"] for z in others if any(s["cursor"]<end and cur<end_of(s) for s in z["spans"])]
            observed_inside = [z["id"] for z in others if any(s["cursor"]<=cur<end_of(s) for s in z["spans"])]
            rec.update(status="partial_unmatched_overlap" if overlap else "unmatched_observation",
                       overlapping_callbacks=overlap, opposite_contains_onset=observed_inside,
                       missing_side="right" if u else "left")
        else:
            x,y = u[0],v[0]
            xs,ys=x["spans"],y["spans"]
            geometry=lambda ss: [(s["cursor"],s["frames"]) for s in ss]
            if x["issues"] or y["issues"]:
                rec["status"]="incomplete_observation"
            elif geometry(xs) != geometry(ys):
                rec["status"]="logical_geometry_drift"
            elif [s["mask"] for s in xs] != [s["mask"] for s in ys]:
                rec["status"]="mask_drift"
            elif [s["signatures"] for s in xs] != [s["signatures"] for s in ys]:
                rec["status"]="state_signature_drift"
                rec["signature_differences"]=[
                    {"cursor":s["cursor"],"fields":sorted(k for k in set(s["signatures"])|set(t["signatures"])
                        if s["signatures"].get(k)!=t["signatures"].get(k))}
                    for s,t in zip(xs,ys) if s["signatures"]!=t["signatures"]]
            else:
                fifo=[(s.get("fifo"),t.get("fifo")) for s,t in zip(xs,ys)]
                comparable=[(s,t) for s,t in fifo if s is not None and t is not None]
                rec["fifo_comparison"]="mismatch" if any(s!=t for s,t in comparable) else (
                    "matched" if len(comparable)==len(fifo) else "partial_or_absent")
                if rec["fifo_comparison"] == "mismatch":
                    rec["status"]="fifo_metadata_drift"
                else:
                    rec["status"]="matched_fingerprints"
                    scale=1e6/a["hz"]
                    def delta(p,q):
                        return round(((q-y["open_tick"])-(p-x["open_tick"]))*scale,3)
                    rec["timing_delta_us"]={k:[delta(s[k],t[k]) for s,t in zip(xs,ys)]
                                            for k in ("stage0_tick","stage4_tick")}
                    rec["timing_delta_us"].update(emit=[delta(i,j) for i,j in zip(x["emit_ticks"],y["emit_ticks"])],
                                                   close=delta(x["close_tick"],y["close_tick"]))
                    ep=x["physical"]["attempted_edge"], y["physical"]["attempted_edge"]
                    phase=round((y["physical"]["lease_phase_ticks"]-x["physical"]["lease_phase_ticks"])*scale,3)
                    rec.update(physical_edge_delta=ep[1]-ep[0], phase_delta_us=phase,
                               physical_drift=ep[1]!=ep[0] or abs(phase)>drift_us)
        out.append(rec)
    for side, rs in (("left",l),("right",r)):
        for row in rs:
            if not row["spans"]:
                out.append(dict(cursor=None,status="incomplete_observation",left=[view(row)] if side=="left" else [],
                                right=[view(row)] if side=="right" else []))
    counts={k:sum(z["status"]==k for z in out) for k in sorted({z["status"] for z in out})}
    return dict(schema=SCHEMA, counts=counts, left_image=left.get("image"),right_image=right.get("image"),
                left_dma_sha256=a["trace_sha256"],right_dma_sha256=b["trace_sha256"],
                left_failed_physical_edges=a["failed_edges"],right_failed_physical_edges=b["failed_edges"],
                coverage_note="Only captured callbacks; missing observations do not prove skipped execution.",
                state_note="Equal named fingerprints are evidence only for sampled state ranges/schema, not byte or PCM equality.",
                clock_note="Timing deltas are candidate minus reference relative to each callback's own open; DMA witnesses stay at each physical edge.",
                results=out)

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("left",type=Path); p.add_argument("right",type=Path)
    p.add_argument("left_dma",type=Path); p.add_argument("right_dma",type=Path)
    p.add_argument("--phase-drift-us",type=float,default=50)
    args=p.parse_args()
    try:
        print(json.dumps(compare(json.loads(args.left.read_text()),json.loads(args.right.read_text()),
                          witness(args.left_dma),witness(args.right_dma),args.phase_drift_us),indent=2))
    except (ValueError,KeyError,TypeError) as exc:
        p.exit(2,f"Invalid evidence: {exc}\n")
