#!/usr/bin/env python3
"""Check PC-relative control transfers in both copied firmware code ranges."""
import argparse
import re
import subprocess
from pathlib import Path

TARGET=re.compile(r":\s*([0-9a-f]+)\s*>")
CONTROL=re.compile(r"\b(?:call|goto)\b")
REGISTER=re.compile(r"\b(?:call|goto)\s+r\d+\b")
ROW=re.compile(r"^\s*([0-9a-fA-F]+):\s+((?:[0-9a-fA-F]{2}\s+)+)(.*)$")

def run(elf,nm,objdump,decoder):
    sym={}
    for l in subprocess.check_output([nm,"-nS",elf],text=True).splitlines():
        w=l.split()
        if len(w) in (3,4):
            sym[w[-1]]=int(w[0],16)
    lo,split,stop=(sym[k] for k in ("_s1_hot_load","_s1_hot_load_end","_delay_lease_load_end"))
    if not lo<split<stop:
        raise ValueError("missing copied-code extents")
    listing=subprocess.check_output([objdump,"-d","--mcpu=r3",f"--start-address={lo:#x}",f"--stop-address={stop:#x}",elf],text=True)
    rows={}; vendor={}
    lines=listing.splitlines()
    for index,l in enumerate(lines):
        if (m:=ROW.match(l)):
            pc=int(m[1],16)
            op=m[3].strip()
            if lo<=pc<stop and op and not op.startswith("< ") and "<unknown instruction>" not in op:
                rows[pc]=m[2].strip()
                if CONTROL.search(op) and not REGISTER.search(op):
                    t=TARGET.search(op)
                    if not t and index+1<len(lines) and not ROW.match(lines[index+1]):
                        t=TARGET.search(lines[index+1])
                    if not t:
                        raise ValueError(f"cannot classify vendor control instruction at {pc:#x}: {op}")
                    vendor[pc]=int(t[1],16)
    if not rows:
        raise ValueError("no copied instructions decoded")
    enc="".join(f"{pc:x}: {data}\n" for pc,data in rows.items())
    listing=subprocess.check_output([decoder,"--describe","/dev/stdin"],text=True,input=enc)
    bad=[]; count=0; seen=set(); native={}
    for l in listing.splitlines():
        pc,dec=l.split("|",1)
        at=int(pc,16)
        if at not in rows or at in seen:
            raise ValueError(f"unexpected or duplicate decoder PC {at:#x}")
        seen.add(at)
        if dec.startswith("T "):
            count+=1
            dst=int(dec[2:],16)
            native[at]=dst
            if not lo<=dst<(split if at<split else stop):
                bad.append((at,dst))
    if vendor!=native:
        src_only=sorted((vendor.keys()-native.keys()))
        dec_only=sorted((native.keys()-vendor.keys()))
        wrong=sorted(k for k in vendor.keys()&native.keys() if vendor[k]!=native[k])
        raise ValueError(f"relative-control decoders disagree: vendor-only {src_only[:8]}, "
                         f"independent-only {dec_only[:8]}, different targets {wrong[:8]}")
    if not count:
        raise ValueError("no relative transfers decoded")
    return count,bad

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("elf","nm","objdump","decoder"):
        p.add_argument(k,type=Path)
    n,b=run(**vars(p.parse_args()))
    print(f"Decoded {n} relative transfers; {len(b)} outside their copied execution domain.")
    for at,dst in b:
        print(f"{at:#010x} -> {dst:#010x}")
    if b:
        raise SystemExit(2)
