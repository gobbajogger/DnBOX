#!/usr/bin/env python3
"""Join host workload snapshots to native render PC boundaries and commits.

A joined row is an observation, never qualification or a route recommendation.
No elapsed core cycles are inferred from core-1's slice-local 'spent' field.
"""
import json
import re
import sys
from collections import defaultdict

PREFIX="dnbox-workload-v1,"
CONTROL=set(("osc1 osc2 balance vol1 vol2 sub_volume sub_octave sub_square fm_volume fm_amount noise cutoff "
    "resonance filter_mix filter_env filter_type mono lfo_cutoff lfo_resonance lfo_filter_mix lfo_fm "
    "phaser widen room_enable room_mix delay_enable delay_mix pan_amount crush_rate").split())
PCS = {
    "plan":{"0200d350","01c151d0"},
    "render_start":{"0200cb2a","01c149aa"},
    "render_done":{"0200cb2e","01c149ae"},
    "bass_wait_enter":{"0200ce26","01c14ca6"},
    "bass_mix_enter":{"0200ce30","01c14cb0"},
}
HEX2=re.compile(r"[0-9a-f]{8}:[0-9a-f]{8}")
SERVICE=set(("valid kit808 kit909 break_active break_voices break_reverse_mask split808 body808 "
             "prefix808 peer_chicago solo project_revision preset_requests job_cost24").split())

def need(yes,label):
    if not yes:
        raise ValueError(label)

MOTION_CONTROLS=set(("osc1 osc2 balance vol1 vol2 sub_volume fm_volume fm_amount noise cutoff "
    "resonance filter_mix filter_env phaser widen room_enable room_mix delay_enable delay_mix pan_amount crush_rate").split())

def motion(lane):
    names=lane.get("moving",[])
    need(isinstance(names,list) and all(isinstance(k,str) and k in MOTION_CONTROLS for k in names)
         and len(set(names))==len(names),"invalid smooth-control movement")
    return set(names)

def lane_valid(lane, n):
    need(lane.get("lane")==n and lane.get("kind")==2 and lane.get("status")==1,"not live S1 lane")
    need(lane.get("arp") in (0,1) and (lane.get("program") in range(906) or lane.get("program")==65535),"unknown program/ARP")
    roots=lane.get("roots",[])
    counts=[lane.get(x) for x in ("held","damper","release")]
    need(all(type(v)is int and 0<=v<=6 for v in counts) and len(roots)==6
         and all(type(v)is int and -1<=v<=127 for v in roots) and sum(counts)==sum(v>=0 for v in roots),
         "missing/inconsistent voice evidence")
    motion(lane)
    c=lane.get("controls",{})
    need(set(c)==CONTROL and all(isinstance(x,str) and HEX2.fullmatch(x) for x in c.values()),
         "missing bit-stable oscillator/filter/FX controls")

def parse(lines):
    marks=defaultdict(list)
    bass=defaultdict(list)
    stage=defaultdict(list)
    callbacks={}
    for pos,line in enumerate(lines):
        line=line.rstrip("\n")
        if "intervention," in line:
            raise ValueError("intervention marker in stock observation")
        if line.startswith(PREFIX):
            w=json.loads(line.removeprefix(PREFIX))
            marks[w["callback_before"],w["frame"]].append((pos,w))
        elif line.startswith("dnbox-bass-boundary,"):
            _,t,spent,c,tag,pc,cb,f,arg,st,mask,_=line.split(',')
            bass[int(cb),int(f)].append((pos,tag,pc,*map(int,(t,spent,c,arg,st,mask))))
        elif line.startswith("dnbox-onset-stage,"):
            _, t, core, spent, addr, value, cb, f, arg, prev, mask, nxt=line.split(',')
            if addr in ("01c3b8f4","01c3b5f4"):
                stage[int(cb),int(f)].append((pos,addr,*map(int,(value,t,core,spent,arg,prev,mask,nxt))))
        elif line.startswith("dnbox-callback,"):
            _,mark,t,cb,f,_us,_late,g,a,_half,_due,_a,_b=line.split(',')
            k=(mark,int(cb))
            need(k not in callbacks,"duplicate callback")
            callbacks[k]=(pos,*map(int,(t,f,g,a)))
    need(bool(marks),"no workload records")
    result=[]
    for (cb,frame), trace in sorted(marks.items()):
        g=lambda mark,core: [(p,v) for p,v in trace if (v["mark"],v["core"])==(mark,core)]
        plans=g("plan",0)
        need(len(trace)==5 and len(plans)==1, "incomplete or duplicate plan/render samples")
        pp,p=plans[0]
        mask=p["mask"]
        need(mask in (6,7,10,11) and p["stage"]==0 and p["pc"] in PCS["plan"] and p["arg"]&255==0,
             "not a stock full-span dual S1 route")
        need(all(v["arg"]==p["arg"] and v["mask"]==mask and v["guard"]==0 and v["applied"]==0 for _,v in trace),
             "guard, short span, or route changed inside DSP")
        start=callbacks.get(("start",cb))
        end=callbacks.get(("end",cb+1))
        need(start is not None and end is not None and end[2]-start[2]==512
            and frame in (start[2],start[2]+256) and start[3:]==(0,0) and end[4]==0
            and start[0]<pp<end[0] and start[1]<=p["tick"]<end[1], "missing matching uncut callback")
        lanes=p.get("lanes",[])
        svc=p.get("services",{})
        need(len(lanes)==2 and set(svc)==SERVICE and svc["valid"] is True
             and 0<svc["kit808"]<8192 and 0<=svc["kit909"]<2048 and bool(mask&1)<=bool(svc["kit909"])
             and svc["split808"]==0 and svc["body808"]==1 and svc["peer_chicago"]==0,
             "missing native service evidence or unexpected service dispatch")
        need(svc["break_active"] in (True,False) and 0<=svc["break_voices"]<=2
             and 0<=svc["break_reverse_mask"]<=3 and len(svc["preset_requests"])==2 and len(svc["job_cost24"])==5,
             "malformed BREAK/service evidence")
        commits=[x for x in stage[cb,frame] if x[1]=="01c3b8f4"]
        writes=[x for x in stage[cb,frame] if x[1]=="01c3b5f4"]
        need(len(writes)==1 and writes[0][2]==mask and writes[0][4]==0
             and writes[0][0]<pp and writes[0][3]<=p["tick"],
             "missing published route or dispatcher fallback")
        cores=(int(bool(mask&4)),int(bool(mask&8)))
        need([v[2] for v in commits]==[0,1,2,3,4]
             and [v[4] for v in commits]==[0,mask&1,1,*cores]
             and commits[0][0]<pp<commits[1][0] and commits[4][0]<end[0]
             and all(v[6]==p["arg"] for v in commits)
             and all(v[8]==mask for v in commits[1:]),
             "incomplete or reordered commit/service evidence")
        out=[]
        for n,c in enumerate(cores):
            f=lanes[n]
            lane_valid(f,n)
            ticks={}
            moving=motion(f)
            previous=pp
            for tag in ("render_start","render_done","bass_wait_enter","bass_mix_enter"):
                m=[v for v in bass[cb,frame] if (v[1],v[5])==(tag,c)]
                need(len(m)==1,"missing/duplicate DSP or mix PC")
                pos,_,pc,t,spent,_,a,st,actual_mask=m[0]
                need(pc in PCS[tag] and a==p["arg"] and actual_mask==mask and previous<pos<commits[3+n][0]
                     and p["tick"]<=t<=commits[3+n][3], "invalid DSP/mix PC provenance")
                previous=pos
                if tag in ("render_start","render_done"):
                    gg=g(tag,c)
                    need(len(gg)==1, "missing lane at exact DSP boundary")
                    q,w=gg[0]
                    need(q+1==pos and (w["pc"],w["tick"],w["spent"],w["stage"])==(pc,t,spent,st),
                         "lane sample not at exact DSP boundary")
                    lane=w["lane_state"]
                    lane_valid(lane,n)
                    need(all(lane[k]==f[k] for k in ("kind","status","arp","program")),
                         "voice dispatch identity changed during render")
                    moving.update(motion(lane))
                    for key in CONTROL:
                        current,target=lane["controls"][key].split(":")
                        start_current,start_target=f["controls"][key].split(":")
                        need(target==start_target and (current==start_current or key in moving),
                             "unreported control movement or a target edit during render")
                    if tag=="render_start":
                        need(all(lane[k]==f[k] for k in ("held","damper","release","roots")),
                             "voice ownership changed between plan boundary and render")
                if tag=="bass_mix_enter":
                    need(st>=2+n and commits[2+n][0]<pos, "mix entered before predecessor commit")
                ticks[tag]={"tick":t,"slice_spent":spent,"pc":pc,"stage_before":st}
            out.append(dict(f, factory=(f["program"]+1 if f["program"]!=65535 else None), core=c,
                            trace=ticks, mix_commit_tick=commits[3+n][3], motion_observed=sorted(moving)))
        result.append(dict(proof="passive-boundary-observation", policy_eligible=False,
                           callback_before=cb,frame=frame,frames=256,mask=mask,
                           guard_at_callback_end=end[3],lanes=out,services=svc,
                           control_class="transition" if any(l["motion_observed"] for l in out) else "stable",
                           plan_tick=p["tick"],plan_pc=p["pc"],commit_ticks=[v[3] for v in commits[1:]],
                           limitations=["independent DMA/PCM parity not validated by parser",
                                        "no counterfactual, relative benefit, or parameter-generation proof"]))
    return result

if __name__=="__main__":
    try:
        if len(sys.argv)!=2:
            raise ValueError("usage: receipt.py RUN.LOG")
        with open(sys.argv[1]) as f:
            for row in parse(f):
                print(json.dumps(row,separators=(",",":")))
    except (ValueError,TypeError,KeyError,OSError) as exc:
        sys.exit(f"NOT ADMITTED: {exc}")
