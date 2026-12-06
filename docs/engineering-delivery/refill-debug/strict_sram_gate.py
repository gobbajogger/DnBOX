#!/usr/bin/env python3
"""SRAM-baseline admission. Reject rather than score a reset or flash fallback."""
import argparse
import json
import re
import struct
from pathlib import Path

RAM_BASE = 0x01c00000
CRASH_MAGIC = 0x43525348
PC_LINE = re.compile(r"^pc \d+ [01] ([0-9a-fA-F]{8}) ")

def addresses(path):
    return {w[-1]: int(w[0],16) for line in path.read_text().splitlines()
            if len(w:=line.split()) in (3,4)}

def plan(s, start, stop, entry):
    if not 0 <= start < stop:
        raise ValueError("empty observation window")
    lo, hi = s["_s1_hot_load"], s["_s1_hot_load_end"]
    origin, end = s["_s1_hot_start"], s["_s1_hot_limit"]
    if not RAM_BASE <= origin < end <= RAM_BASE + 0x100000 or end-origin != hi-lo:
        raise ValueError("inconsistent protected hot-code extent")
    if not lo <= s[entry] < hi:
        raise ValueError("chosen witness is not permanent copied code")
    pc = origin + s[entry] - lo
    return f"pc {pc:08x}\nticks {start} {stop}\n"

def check_run(run,entry):
    s = addresses(run/"symbols")
    target = int(plan(s,0,1,entry).splitlines()[0].split()[1],16)
    ram = (run/"ram").read_bytes()
    if len(ram)!=0x100000:
        raise ValueError("unexpected captured RAM size")
    def read(name,index=0):
        p=s[name]-RAM_BASE+4*index
        if not 0<=p<=len(ram)-4:
            raise ValueError("terminal symbol outside captured RAM")
        return struct.unpack_from("<I",ram,p)[0]
    with (run/"dma.jsonl").open() as dma:
        history=[e["reason"] for l in dma if (e:=json.loads(l)).get("event")=="dma_epoch"]
    crash_count=read("fm1_crash",1) if read("fm1_crash")==CRASH_MAGIC else 0
    observed_boundary=read("fm1_guard_ram_hi")
    actual_delta=read("s1_hot_delta")
    wanted_delta=(s["_s1_hot_start"]-s["_s1_hot_load"]) & 0xffffffff
    hits=0
    with (run/"run.log").open() as log:
        for l in log:
            if (m:=PC_LINE.match(l)) and int(m.group(1),16)==target:
                hits+=1
    problems=[]
    if history != ["arm"]:
        problems.append(f"DMA epochs {history!r}, expected one uninterrupted arm")
    if crash_count:
        problems.append(f"retained crash count {crash_count}")
    if observed_boundary!=s["_s1_hot_controller_end"]:
        problems.append(f"checked controller boundary not active ({observed_boundary:#x})")
    if actual_delta!=wanted_delta or actual_delta==0:
        problems.append(f"no active SRAM alias (observed {actual_delta:#x}, wanted {wanted_delta:#x})")
    if not hits:
        problems.append(f"no live SRAM execution of {entry} at {target:#x}")
    if problems:
        raise ValueError("not comparable to SRAM baseline: "+"; ".join(problems))
    return dict(execution="sram", entry=entry, live_pc=f"{target:#x}", hits=hits,
                active_alias=f"{actual_delta:#x}", dma_epochs=history, crash_count=crash_count)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("run",type=Path)
    p.add_argument("--entry",default="voice_run_generic")
    p.add_argument("--map",type=int,nargs=2,metavar=("START_TICK","STOP_TICK"))
    a=p.parse_args()
    try:
        if a.map:
            print(plan(addresses(a.run/"symbols"),*a.map,a.entry),end="")
        else:
            print(json.dumps(check_run(a.run,a.entry),indent=2))
    except (ValueError, OSError, KeyError) as e:
        p.exit(2,f"{e}\n")
