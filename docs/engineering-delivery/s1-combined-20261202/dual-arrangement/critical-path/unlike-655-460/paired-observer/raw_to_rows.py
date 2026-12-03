#!/usr/bin/env python3
"""Conservative raw stage snapshots -> sustained exactly paired schema."""
import argparse
import ast
import gzip
import hashlib
import json
from pathlib import Path
from paired import PINS
from stage_config import FIELDS, ROOTS

NAMES=("dac.s16le","dma.jsonl","flash.bin","ram.bin")


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def span_bound(pcmarker):
    tick,core,lo,hi,*_=pcmarker
    return [tick+lo,tick+hi] if core==1 else [tick,tick]


def collect(stream):
    row=None
    last_extent=None
    callback=None
    result=[]
    def finish(limit):
        nonlocal row
        if row is None:
            return
        s=row["start"]
        part_roots=[]
        part_args=row["renders"]
        for lane in range(2):
            part_roots.append([s[f"{lane}_{kind}_{i}"] for i in range(6) for kind in ("root","stage")])
        marks=row["stages"]
        ack=row["acks"].get(row["submit"][0]) if len(row["submit"])==1 else None
        if ack is None or any(t is None for t in marks) or len(part_args)!=2:
            row=None
            return
        # Lane ownership follows actual renderer. Stage 0 is C0 and exact;
        # if the kit owner is unproved keep the entire stretch bound.
        stages=[marks[0]]
        for stage in range(1,5):
            inferred=(part_args[stage-3]["core"] if stage in (3,4) else None)
            stages.append(marks[stage] if inferred==0 else [marks[0][0],limit])
        result.append(dict(logical=s["seq_ext_now"],n=row["n"],steps=[s[f"step{i}"] for i in range(5)],
                           voices=part_roots, clean_progress=row["continuous"] and row["stable"],
                           anchor_complete=row["full"] and all(x.get("end") is not None for x in part_args.values()),
                           a=part_args[0],b=part_args[1],stages=stages,ack=ack,
                           xruns_during=max(0,row["xruns"]-s["xruns"])))
        row=None
    for line in stream:
        if line.startswith("dnbox-stage "):
            _,tick,addr,_,snapshot=line.split(maxsplit=4)
            tick=int(tick)
            if tick<12_672_000_000 or tick>=24_480_000_000:
                continue
            addr=int(addr,16)
            vals=ast.literal_eval(snapshot)
            if len(vals)!=len(FIELDS):
                raise ValueError("unmatched exact stage configuration")
            snap=dict(zip(FIELDS,vals))
            if addr==FIELDS["in_audio"][0]:
                if snap["in_audio"]==1:
                    if callback is not None:
                        raise ValueError("unclosed audio owner")
                    callback=snap["half"]
                elif snap["in_audio"]==0:
                    if row is not None:
                        row["xruns"]=snap["xruns"]
                        row["full"]&=callback is not None and snap["half"]==callback+1
                    finish(tick)
                    callback=None
                continue
            if row is not None and addr in VOICE_ADDR:
                row["stable"] = False
            if addr!=FIELDS["stage"][0] or callback is None:
                continue
            stage=snap["stage"]
            if stage==0:
                finish(tick)
                n=(snap["framearg"]&255) or 256
                if snap["half"]!=callback:
                    raise ValueError("stage0 outside recorded callback")
                logical=snap["seq_ext_now"]
                row=dict(start=snap,n=n,stages=[[tick,tick],None,None,None,None],
                         renders={}, stack={}, submit=[],acks={},stable=True,full=True,
                         continuous=last_extent==logical, xruns=snap["xruns"])
                last_extent=(logical+n)&0xffffffff
            elif row is not None and stage in (1,2,3,4):
                if row["stages"][stage] is not None:
                    row["full"]=False
                row["stages"][stage]=[tick,tick]
            continue
        if row is None or not line.startswith("dnbox-room2,"):
            continue
        f=line.rstrip().split(",")
        tick,core,lo,hi=map(int,f[1:5])
        pc, owner, n =f[5],int(f[12],16),int(f[16])
        job,done,bad=map(int,f[7:10])
        time=span_bound([tick,core,lo,hi])
        if pc=="0200a0fa" and core==0:
            row["submit"].append(job)
        elif pc=="01c00f9e" and core==1 and job==done and bad==0:
            row["acks"][job]=time
        elif pc=="0200a240":
            if owner not in ROOTS or n!=row["n"] or core in row["stack"]:
                row["full"]=False
                continue
            lane=ROOTS.index(owner)
            if lane in row["renders"]:
                row["full"]=False
                continue
            row["renders"][lane]=dict(core=core,ready=time,end=None)
            row["stack"][core]=lane
        elif pc=="0200b98c":
            if core not in row["stack"]:
                row["full"]=False
                continue
            row["renders"][row["stack"].pop(core)]["end"]=time
    # No guessed close for the last partially logged callback.
    return result


VOICE_ADDR={addr for name,(addr,_) in FIELDS.items() if "_root_" in name or "_stage_" in name}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("board",choices=PINS)
    p.add_argument("order",choices=("forward","reverse"))
    p.add_argument("elf",type=Path)
    p.add_argument("capture",type=Path)
    p.add_argument("baseline",type=Path)
    a=p.parse_args()
    pin=sha(a.elf)
    fixed=json.loads(Path(__file__).with_name("baseline-pins.json").read_text())[f"{a.board}/{a.order}"]
    if pin!=PINS[a.board] or any(sha(a.capture/f)!=fixed[f] or sha(a.baseline/f)!=fixed[f] for f in NAMES):
        p.error("exact phase-0 firmware/artifact parity not established")
    path=a.capture/"run.log.gz"
    with (gzip.open(path,"rt") if path.exists() else (a.capture/"run.log").open()) as stream:
        rows=collect(stream)
    if not rows:
        p.error("no closed stretches from exact passive marker config")
    out=dict(board=a.board,elf=pin,phase_ms=0,
             programs=[655,460] if a.order=="forward" else [460,655],
             raw_hashes_match=True,rows=rows)
    print(json.dumps(out,separators=(",",":")))


if __name__=="__main__":
    main()
