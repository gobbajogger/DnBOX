"""Fail-closed minimum discovery evidence; this file is not a native observer."""
import argparse, json
from pathlib import Path
from tape import sha

def positive(o, key, minimum=1):
    if type(o.get(key)) is not int or o[key]<minimum:
        raise ValueError(f"missing/invalid {key}")
    return o[key]

def validate(tape,tape_hash, row, trace_hash, expectations):
    if row.get("midi_sha256")!=tape["midi_sha256"] or row.get("tape_sha256")!=tape_hash:
        raise ValueError("native observations are not bound to the tape")
    if row.get("trace_sha256")!=trace_hash:
        raise ValueError("native observation trace hash mismatch")
    if row.get("programs")!=tape["programs"] or row.get("model")!=tape["model"]:
        raise ValueError("native lane or model mismatch")
    if row.get("triggered_909_808")!=[11,11] or row.get("loops")!=5:
        raise ValueError("full arrangement not verified")
    windows=row["windows"]
    wanted=[w["name"] for w in tape["windows"]]
    if set(windows)!=set(wanted):
        raise ValueError("missing/shortened or out-of-order observation windows")
    for w in tape["windows"]:
        name=w["name"]; observed=windows[name]
        if any(observed.get(f)!=w[f] for f in ("start_ms","end_ms")):
            raise ValueError("shifted observer window")
        positive(observed,"scored_halves")
        positive(observed,"peak_refill_us")
        positive(observed,"guard_activations",0)
        positive(observed,"firmware_xruns",0)
        positive(observed,"dma_failed_edges",0)
        positive(observed,"concurrent_arrangement_spans")
        lanes=observed["lanes"]
        if len(lanes)!=2 or len(expectations)!=2:
            raise ValueError("missing lane observations")
        for i in range(2):
            p=tape["programs"][i]; lane=lanes[i]
            if not p: continue
            exp=expectations[i]
            if lane.get("program")!=p or lane.get("arp_enabled") is not (tape["mode"]=="authored-dual"):
                raise ValueError("native patch/ARP route mismatch")
            if name in ("held","authored_arp_early","authored_arp_late","retrigger_held"):
                got=positive(lane,"peak_simultaneous_sounding")
                if got!=positive(exp,"expected_sounding"):
                    raise ValueError("sounding cohort mismatch")
            if name.startswith("authored_arp_"):
                positive(lane,"arp_backend_note_ons")
                positive(lane,"arp_backend_note_offs")
                positive(lane,"arp_fired_snapshots")
            if name in ("release","post_release_idle"):
                positive(lane,"physical_note_offs",6)
                if lane.get("ending_held_roots")!=0:
                    raise ValueError("note-off not consumed")
            if name=="staggered_retrigger":
                positive(lane,"physical_note_ons",6)
                positive(lane,"sounding_retriggers")
            if name in ("release","late_tail","post_release_idle"):
                for key in ("dry_active_frames","delay_history_live_frames","room_history_live_frames",
                            "nonzero_delay_return_frames","nonzero_room_return_frames"):
                    positive(lane,key,0)
                if name=="release":
                    for feature in ("delay","room"):
                        if exp.get(feature) is True:
                            positive(lane,f"nonzero_{feature}_return_frames")
                if name=="late_tail" and exp.get("late_wet_required") is True and not (
                    lane["nonzero_delay_return_frames"] or lane["nonzero_room_return_frames"]):
                    raise ValueError("expected late wet response not exercised")
                if name=="post_release_idle":
                    positive(lane,"zero_root_frames")
                    positive(lane,"zero_root_and_no_dry_frames")
                    if exp.get("require_fully_idle") is True:
                        positive(lane,"idle_dsp_frames")
    return {"observer_evidence_verified":True}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for f in ("tape","observations","raw_trace","expectations"):
        parser.add_argument(f,type=Path)
    a=parser.parse_args()
    def read(f): return json.loads(f.read_text())
    try:
        out=validate(read(a.tape),sha(a.tape),read(a.observations),sha(a.raw_trace),read(a.expectations))
    except (ValueError,KeyError,TypeError,OSError) as e:
        parser.exit(2,f"observer: {e}\n")
    print(json.dumps(out,sort_keys=True))
if __name__=="__main__":
    main()
