import subprocess, struct, sys, json
from pathlib import Path
elf,ram=map(Path,sys.argv[1:])
syms={line.split()[-1]:int(line.split()[0],16)-0x01c00000 for line in subprocess.check_output(['nm','-S',str(elf)],text=True).splitlines() if len(line.split()) in (3,4)}
data=ram.read_bytes()
print(json.dumps({n:struct.unpack_from('<I',data,a)[0] for n,a in syms.items() if n in ('d9_post_sample_ticks','d9_near_sample_ticks','d9_near_extra_ticks')},sort_keys=True))
