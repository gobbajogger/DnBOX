import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
t = Path(__file__).resolve().parent
name = sys.argv[1]
run = t / (name + "-run")
elf = t / ("out-" + name) / "full-tails-pro.elf"
syms = {}
for line in subprocess.run(["nm","-S",elf], capture_output=True, text=True,check=True).stdout.splitlines():
    f = line.split()
    if len(f) == 4:
        syms[f[3]] = int(f[0],16)-0x1c00000,int(f[1],16)
ram = (run / "ram.bin").read_bytes()
def region(name):
    p,n=syms[name]
    assert 0 <= p < len(ram) and p+n <= len(ram)
    return ram[p:p+n]
def u32(name):
    data=region(name)
    return struct.unpack("<"+"I"*(len(data)//4),data)
log = (run / "run.log").read_text()
assert all(x in log for x in ("panel.ppm at 8000 ms","skipped 0 cycles","flash: 0 erases / programs"))
events=re.findall(r"\[\s*(52\d\d) ms\] usb out: ((?:91 )[0-9a-f ]+)\n", log)
assert events==[(str(5200+i*3),f"91 {v:02x} 58") for i,v in enumerate([50,54,57,61,64,67])]
part = region("original_bass")
layout = struct.unpack("<17I", (t/"handoff/fixture/target-layout.bin").read_bytes())
psize,held,fired,count,width=struct.unpack("<5I",(t/"handoff/fixture/live-arp-layout.bin").read_bytes())
assert psize==layout[0] and len(part)==2*psize
assert (part[held],bool(part[fired]),int.from_bytes(part[count:count+width],"little"))==(6,True,6)
assert tuple(struct.unpack_from("<f", part, layout[5]+4*i)[0] for i in layout[-4:])==(1.,.5,1.,.36250001192092896)
assert all(u32("eng_hit_ms")) and all(struct.unpack("<5H",region("eng_peak")))
assert [struct.unpack_from("<Bb", part, offset+layout[1]) for offset in (0,psize)]==[(2,1),(0,1)]
assert (run/"flash.bin").read_bytes()==(t/(name+"-stage")/"seed.bin").read_bytes()
h=u32("x0x_dbg")
assert h[10]==1
r=dict(peak_callback_us=h[2],fw_xruns=h[5],completions=h[1],six_active=True)
if name in ("count","stage"):
    row=u32("s1c_admission_receipt")
    stride=34 if name=="stage" else 10
    assert len(row)==4+4*stride and row[0]>0 and row[3]>0
    keys=("global","edge_only","fast","refresh","stage","refresh_stage","pole","refresh_pole","stage_pole","refresh_stage_pole")
    if name=="stage":
        keys = keys + tuple(f"{tag}_{k}" for tag in ("prior_gate_or_mode","attack_horizon","balance") for k in keys[2:])
    r["counted_peak"]={"us":row[0],"at_ms":row[1],"callback":row[2],"main":dict(zip(keys,row[4:4+stride])),"peer":dict(zip(keys,row[4+stride:4+2*stride]))}
    r["counted_live"]={"callbacks":row[3],"main":dict(zip(keys,row[4+2*stride:4+3*stride])),"peer":dict(zip(keys,row[4+3*stride:4+4*stride]))}
print(json.dumps(r,indent=2))
