"""Read back native oscillator admission for all sounding voices."""
import json,os,subprocess,struct,sys
from pathlib import Path
size,c,t,flag,kind,frac,vo,vs,dto,stage=struct.unpack('<10I',Path(sys.argv[1]).read_bytes())
elf,state=sys.argv[2:]
nm=os.environ['JIELI_TOOLCHAIN']+'/pi32v2/bin/nm'
addr=int(next(l.split()[0] for l in subprocess.check_output([nm,'-S',elf],text=True).splitlines() if l.endswith(' original_bass')),16)-0x1c00000
state=Path(state).read_bytes()
out=[]
for i in range(2):
   off=addr+i*size
   voices=[struct.unpack_from('<2f',state,off+vo+j*vs+dto) for j in range(6) if state[off+vo+j*vs+stage]]
   out.append(dict(c=struct.unpack_from('<2f',state,off+c),kinds=struct.unpack_from('<2i',state,off+kind),
      frac=struct.unpack_from('<2f',state,off+frac),mode=hex(struct.unpack_from('<I',state,off+flag)[0]),dt=voices))
print(json.dumps(out))
