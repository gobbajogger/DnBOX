#!/usr/bin/env python3
"""Read the overload-guard witness from a matched, unmodified default build.

Not a qualification gate by itself: ELF/flash identity, reset-free boot provenance,
independent refill/store coverage, waveform and deadline checks remain separate.
"""
import argparse
import json
import struct
import subprocess
from pathlib import Path

RAM=0x01c00000
FULL_TAIL=struct.pack('<f',3.2e-5)
SPEC={'eng_guard_count':(4,), 'guard_on':(1,4), 'guard_applied':(1,4), 'drum808_quiet':(4,),
      'x0x_dbg':(52,)}

def read_symbols(nm_output):
    names={}
    for line in nm_output.splitlines():
        b=line.split()
        if len(b)==4:
            addr,size,_,name=b
            if addr[0] in '0123456789abcdefABCDEF' and size[0] in '0123456789abcdefABCDEF':
                names.setdefault(name,[]).append((int(addr,16),int(size,16)))
    return names

def observe(symbols,ram,constant_enabled_proof=False):
    def read(name,widths):
        entries=symbols.get(name,())
        if len(entries)!=1:
            raise ValueError(f"{name}: missing or ambiguous")
        addr,size=entries[0]
        off=addr-RAM
        if size not in widths or off<0 or off+size>len(ram):
            raise ValueError(f"{name}: unexpected native RAM layout")
        return ram[off:off+size]
    data={name:read(name,widths) for name,widths in SPEC.items()}
    if 'guard_enabled' in symbols:
        if int.from_bytes(read('guard_enabled',(1,4)),'little')!=1:
            raise ValueError("overload guard was disabled")
    else:
        # LTO folds this flag for the stock, statically enabled build. This
        # evidence must come from linked code/build flags, not the missing symbol.
        if not constant_enabled_proof:
            raise ValueError("no independent proof of constant-enabled default mode")
        for name in ('guard_avg_q8','guard_calm'):
            read(name,(4,))
    dbg=struct.unpack('<13I',data.pop('x0x_dbg'))
    if dbg[0]!=0x44424731 or dbg[10]!=1:
        raise ValueError("not one verified boot")
    return {name:value.hex() for name,value in data.items()}

def window_ok(start,end):
    vals=lambda x: (int.from_bytes(bytes.fromhex(x['eng_guard_count']),'little'),
          int.from_bytes(bytes.fromhex(x['guard_on']),'little'),
          int.from_bytes(bytes.fromhex(x['guard_applied']),'little'),
          bytes.fromhex(x['drum808_quiet']))
    a,b=vals(start),vals(end)
    return ((b[0]-a[0])&0xffffffff)==0 and a[1:]==b[1:]==(0,0,FULL_TAIL)

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('elf',type=Path)
    a.add_argument('start_ram',type=Path)
    a.add_argument('end_ram',type=Path)
    a.add_argument('--constant-enabled-proven',action='store_true',
          help='Assert only with independently verified flags/link and no PERF guard override')
    v=a.parse_args()
    s=read_symbols(subprocess.check_output(['nm','-S',str(v.elf)],text=True))
    try:
        start=observe(s,v.start_ram.read_bytes(),v.constant_enabled_proven)
        end=observe(s,v.end_ram.read_bytes(),v.constant_enabled_proven)
        ok=window_ok(start,end)
        print(json.dumps(dict(start=start,end=end,guard_witness_pass=ok)))
        return 0 if ok else 1
    except ValueError as e:
        print(json.dumps(dict(guard_witness_pass=False,error=str(e))))
        return 1

if __name__=='__main__':
    raise SystemExit(main())
