#!/usr/bin/env python3
"""Attribute source intervals only after proving machine-body bytes equal."""
from collections import Counter
import bisect, re, struct, subprocess

def bytes_at(elf,pc,n):
    raw=elf.read_bytes()
    if raw[:6]!=b'\x7fELF\x01\x01':raise ValueError('Not a little-endian 32-bit ELF')
    phoff=struct.unpack_from('<I',raw,28)[0]
    psz,pn=struct.unpack_from('<HH',raw,42)
    for i in range(pn):
        ty,off,va,pa,fsize,msize,flags,align=struct.unpack_from('<8I',raw,phoff+i*psz)
        if ty==1 and va<=pc and pc+n<=va+fsize:
            return raw[off+pc-va:off+pc-va+n]
    raise ValueError(f'No file-backed program byte interval for {pc:x}+{n:x}')
def tables(elf,debug,slots,readelf='readelf'):
    lines=subprocess.run([readelf,'--debug-dump=decodedline',str(debug)],capture_output=True,check=True,text=True).stdout
    rows={}
    for l in lines.splitlines():
        p=re.match(r'^\s*(\S+)\s+(\d+|-)\s+(0x[0-9a-f]+)\s*',l)
        if p:
            name,line,pc=p.groups()
            pc=int(pc,16)
            if any(lo<=pc<hi for lo,hi in slots.values()):
                rows.setdefault(pc,set()).add((name.rsplit('/',1)[-1],int(line) if line.isdigit() else 0))
    if not rows:return None
    for name,(lo,hi) in slots.items():
        if bytes_at(elf,lo,hi-lo)!=bytes_at(debug,lo,hi-lo):
            raise ValueError(f'Debug line map body differs: {name}')
    starts=sorted(rows)
    def lookup(pc,fn):
        i=bisect.bisect_right(starts,pc)-1
        if i<0:return None
        begin=starts[i]
        if begin<slots[fn][0]:return None
        r=rows[begin]
        if len(r)!=1:return None
        name,line=next(iter(r))
        return line if name=='s1c.c' and line else None
    return lookup

def voice_group(line):
    if line is None:return 'unattributed'
    # Lines of the pinned 58f377/a24f21 s1c.c. Inlined helper lines
    # are kept separate from caller text rather than guessed.
    for name,a,b in (
        ('control_inline',659,776),('envelope',879,935),('control_check',936,949),
        ('osc_dispatch',950,968),('sub',969,992),('fm',993,1021),
        ('noise',1022,1040),('filter_mix',1041,1071)
    ):
        if a<=line<=b:return name
    # FM-specific phase step arithmetic or its general helper.
    if 54<=line<=67:return 'phase_step_inline'
    return 'other_source'
