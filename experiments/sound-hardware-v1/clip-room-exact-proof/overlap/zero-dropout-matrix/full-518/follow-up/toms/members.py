import json, struct, subprocess, sys
from pathlib import Path
elf,r=map(Path,sys.argv[1:])
syms={line.split()[-1]:int(line.split()[0],16)-0x01c00000 for line in subprocess.check_output(['nm','-S',str(elf)],text=True).splitlines() if len(line.split()) in (3,4)}
d=r.read_bytes()
f={k:struct.unpack_from('<I',d,a)[0] for k,a in syms.items() if k.startswith('d9_tom_') and k.endswith('_ticks')}
print(json.dumps(f,indent=2,sort_keys=True))
