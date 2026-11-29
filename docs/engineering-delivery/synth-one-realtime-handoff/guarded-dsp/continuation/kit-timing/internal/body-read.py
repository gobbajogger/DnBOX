"""Read diagnostic stage timestamps with the exact native ELF. Not a DMA witness."""
import json,re,struct,subprocess,sys
from pathlib import Path
e,ram=sys.argv[1:]
data=Path(ram).read_bytes()
out={}
n=('909_render_and_clear','909_mix','808_render_and_body_wait','808_mix_stage_wait','808_mix','s1_job_excluding_mix_wait','unused','808_body_ready_wait')
for l in subprocess.check_output(['nm','-S',e],text=True).splitlines():
 row=l.split()
 if len(row)!=4 or row[-1] not in ('kit_worst','kit_last_late'):continue
 off,size=int(row[0],16)-0x1c00000,int(row[1],16)
 assert size==72 and 0<=off<=len(data)-size
 half,peak,*v=struct.unpack_from('<18I',data,off)
 assert half>0 and 5000<peak<50000 and max(v)<1000000
 out[row[-1]]={'callback':half,'wall_us':peak,'stage_ticks_hz':24000000,
              'main_us':dict(zip(n,[x/24 for x in v[:8]])),
              'peer_us':dict(zip(n,[x/24 for x in v[8:]]))}
assert len(out)==2
print(json.dumps(out,indent=2))
