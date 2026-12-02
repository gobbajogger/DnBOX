"""Extract only non-pointer Synth One controls/voice state from exact native lane RAM."""
import argparse
from pathlib import Path
import struct
import subprocess
p=argparse.ArgumentParser()
p.add_argument('nm')
p.add_argument('layout',type=Path)
p.add_argument('elf',type=Path)
p.add_argument('ram',type=Path)
p.add_argument('out',type=Path)
p.add_argument('programs',nargs='+',type=int)
a=p.parse_args()
part,kind,status,arp,prog,params,voices,_,_,_,_,voice_size,nvoices,*_=struct.unpack('<17I',a.layout.read_bytes())
assert (params,voices,voice_size,nvoices)==(184,840,184,6)
prefix=2024
row=next(l.split() for l in subprocess.check_output([a.nm,'-nS',a.elf],text=True).splitlines() if l.split()[-1:] == ['original_bass'])
assert int(row[1],16)==2*part
lo=int(row[0],16)-0x01c00000
bits=a.ram.read_bytes()
count=0
with a.out.open('ab') as f:
 for lane in range(2):
  o=lo+lane*part; k=1+struct.unpack_from('<H',bits,o+prog)[0]
  if k not in a.programs: continue
  assert bits[o+kind]==2 and bits[o+status]==1 and bits[o+arp]==0
  assert bits[o+2020]==0  # generic prepared_voice.active
  f.write(struct.pack('<I',k)); f.write(bits[o:o+prefix]); count+=1
assert count>0
