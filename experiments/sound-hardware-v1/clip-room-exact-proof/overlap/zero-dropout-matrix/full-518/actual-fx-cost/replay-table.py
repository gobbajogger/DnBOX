#!/usr/bin/env python3
"""Summarize actual Pro replay evidence; no release predicate."""
import hashlib,json,re,struct,subprocess,sys
from pathlib import Path
t=Path(sys.argv[1])
entries=[('wet baseline','full-pro','run'),('Room mix only','full-pro','room-only'),('Delay mix only','full-pro','delay-only'),('both mixes off','full-pro','neither'),
         ('stage guard, wet','full-pro-stages','run'),('actual Room only','full-pro-stages','room-only'),('actual Delay only','full-pro-stages','delay-only'),('actual both bypassed','full-pro-stages','neither'),
         ('909 integer diff','full-pro-909','run'),('quad post-Room','full-pro-quad','run'),('no adaptive 808 attenuation','full-pro-fixed','run')]
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
out=[]
for display, dirname, runname in entries:
    d=t/dirname; r=d/runname
    rec=(d if runname=='run' else r)/'receipt.json'
    if not rec.exists(): continue
    data=json.loads(rec.read_text())
    assert data['all_parts_state_witness'] and data['frames']==352941 and not data['timing_pass']
    elf=d/'pro.elf'
    ram=(r/'ram.bin').read_bytes()
    at={}
    for line in subprocess.check_output(['nm','-S',elf],text=True,stderr=subprocess.DEVNULL).splitlines():
        words=line.split()
        if len(words)==4 and words[-1] in ('eng_guard_count','guard_applied','drum808_quiet'):
            a,n=int(words[0],16)-0x1c00000,int(words[1],16)
            at[words[-1]]=ram[a:a+n].hex()
    metadata={}
    for line in (d/'build.log').read_text().splitlines():
        if m:=re.fullmatch(r'(XIP free|pool margin): (\d+) B',line): metadata[m[1]]=int(m[2])
        if m:=re.search(r'RAM .data\+\.bss (\d+) B of (\d+)',line): metadata['app_ram']=int(m[1])
    out.append(dict(name=display,elf=sha(elf),pkg=sha(d/'pro.fwsc'),bench_pkg=sha(r/'bench.fwsc'),fd=hashlib.sha256((r/'flash.bin').read_bytes()[0xe5000:0xf4000]).hexdigest(),nor=sha(r/'flash.bin'),fits=metadata,load_guard_terminal_le=at,**data))
print(json.dumps(out,indent=2,sort_keys=True))
