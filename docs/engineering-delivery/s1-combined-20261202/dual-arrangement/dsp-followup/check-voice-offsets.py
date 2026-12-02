#!/usr/bin/env python3
"""Allow a DWARF sibling to label saved PCs only with equal instruction layout."""
import re
import subprocess
import sys

nm, objdump, *elfs = sys.argv[1:]
assert len(elfs)==2
pat = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2} )+)[ \t]+(.*)$")
call = re.compile(r"call [-0-9]+ <([A-Za-z0-9_]+) : ([a-f0-9]+) >")
def read(elf):
    sym = next(l.split() for l in subprocess.check_output([nm,"-nS",elf],text=True).splitlines() if l.split()[-1:]==["voice_run_generic"])
    start,size = int(sym[0],16),int(sym[1],16)
    table = subprocess.check_output([objdump,"-d",f"--start-address={start:#x}",f"--stop-address={start+size:#x}",elf],text=True)
    result=[]
    for l in table.splitlines():
        m=pat.match(l)
        if m and start<=int(m[1],16)<start+size:
            result.append((int(m[1],16)-start,m[2].strip(),m[3].strip()))
    assert result
    return start,size,result

a,b=map(read,elfs)
assert a[1]==b[1] and [x[0] for x in a[2]]==[x[0] for x in b[2]]
adjusted=0
for x,y in zip(a[2],b[2],strict=True):
    if x[1]!=y[1]:
        c,d=call.fullmatch(x[2]),call.fullmatch(y[2])
        assert c and d and c.groups()==d.groups(),(x,y)
        adjusted+=1
print(f"{len(a[2])} instruction locations match; {adjusted} relocated calls target identical symbols; offset {b[0]-a[0]:+#x}")
