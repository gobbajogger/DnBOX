#!/usr/bin/env python3
"""Bind a passive capture to the exact ELF and a four-artifact baseline."""
from pathlib import Path
import hashlib,json,sys
from analyze import analyze
PIN="a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a"
def hashfile(p):
    with open(p,"rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def qualify(elf, control, observed):
    if hashfile(elf)!=PIN: raise ValueError("wrong Pro ELF")
    parity={}
    for n in ("dac.s16le","dma.jsonl","ram.bin","flash.bin"):
        m=hashfile(control/n)
        if m!=hashfile(observed/n): raise ValueError(f"observer changed {n}")
        parity[n]=m
    with (observed/"run.log").open() as f: report=analyze(f)
    return {"elf_sha256":PIN,"parity_sha256":parity,"profile":report}

if __name__=="__main__":
    try:
        print(json.dumps(qualify(*(Path(p) for p in sys.argv[1:])),indent=2))
    except (OSError,ValueError,TypeError) as exc: sys.exit(f"UNQUALIFIED: {exc}")
