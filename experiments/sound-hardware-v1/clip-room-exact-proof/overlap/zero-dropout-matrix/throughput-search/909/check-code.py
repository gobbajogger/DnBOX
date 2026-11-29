import sys,struct,subprocess,hashlib
from pathlib import Path
elfpath, rampath = sys.argv[1:]
elf=Path(elfpath).read_bytes()
ram=Path(rampath).read_bytes()
want={'d9_bus_ram','d9_emit_block_ram','d9_bus','d9_emit_block','_c1_end'}
syms={}
for line in subprocess.check_output(['nm','-S',elfpath],text=True).splitlines():
 f=line.split()
 if len(f) in (3,4) and f[-1] in want:
  syms[f[-1]]=(int(f[0],16),int(f[1],16) if len(f)==4 else 0)
assert syms['_c1_end'][0] < 0x01c01800
_,_,shoff=struct.unpack_from('<III',elf,24)
shentsize,shnum=struct.unpack_from('<HH',elf,46)
def linked(addr,n):
 for i in range(shnum):
  _,kind,flags,start,off,length=struct.unpack_from('<6I',elf,shoff+i*shentsize)
  if kind==1 and flags&2 and start<=addr and addr+n<=start+length:
   return elf[off+addr-start:off+addr-start+n]
 raise ValueError(addr)
for base in ('d9_bus','d9_emit_block'):
 ptr,nptr=syms[base]
 code,ncode=syms[base+'_ram']
 assert nptr==4 and int.from_bytes(linked(ptr,nptr),'little')==code
 actual=ram[code-0x01c00000:code-0x01c00000+ncode]
 assert linked(code,ncode)==actual
 print(f'PASS {base}: exact native code copy {code:#010x} ({ncode} bytes), immutable function pointer {ptr:#010x}, digest {hashlib.sha256(actual).hexdigest()}')
