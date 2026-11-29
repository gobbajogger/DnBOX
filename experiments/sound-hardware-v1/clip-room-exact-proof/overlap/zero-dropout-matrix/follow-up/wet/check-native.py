#!/usr/bin/env python3
"""Confirm factory program, both FX wet taps and six gates hydrated on the target ABI."""
import json, math, os, re, struct, subprocess, sys
from pathlib import Path
elf, dump, layout = map(Path, sys.argv[1:])
stride, kind_o, status_o, factory_o, target_o, delay_decim_o, delay_o, room_o, room_lp_o, gate_o, voice_stride = [
    int(s) for s in re.findall(r'^\s*\.long\s+(\d+)\s', layout.read_text(), re.M)
]
sym = next(s for s in subprocess.check_output(['nm','-S',str(elf)], text=True).splitlines()
           if s.endswith(' original_bass'))
assert int(sym.split()[1],16) == 2*stride, sym
o = int(sym.split()[0],16) - 0x01c00000 + stride
data = dump.read_bytes()
assert (data[o+kind_o], data[o+status_o]) == (2,1)
profile=os.environ.get('S1_WET_CASE','modulated')
cases=dict(
  modulated=(607,'After the storm',.765,.5,.66475,1/3,.5),
  static=(281,'JEC Atmosquare Lead 2',.7575,.375,.1,.3448275625705719,.5375))
factory,name,rvfb,rvmix,dlfb,dlt,dlmix=cases[profile]
assert struct.unpack_from('<H',data,o+factory_o)[0] == factory-1, 'Factory program did not hydrate' 
def floats(p,n): return struct.unpack_from('<'+'f'*n,data,o+p)
k = dict(RVON=37,RVFB=38,RVMIX=40,DLON=41,DLFB=42,DLT=43,DLMIX=44,ARP=62)
targets = {n:floats(target_o+i*4,1)[0] for n,i in k.items()}
expected = dict(RVON=1,RVFB=rvfb,RVMIX=rvmix,DLON=1,DLFB=dlfb,DLT=dlt,DLMIX=dlmix,ARP=0)
assert all(math.isclose(targets[n],v,rel_tol=1e-6,abs_tol=1e-7) for n,v in expected.items()),targets
# Last active pooled delay and Room output histories being nonzero rule out
# an enabled control whose tap is actually bypassed or whose excitation is zero.
decim=struct.unpack_from('<i',data,o+delay_decim_o)[0]
delay=floats(delay_o,2)
room=floats(room_o,2)
room_lp=floats(room_lp_o,4)
gates=[list(data[o+gate_o+voice_stride*i:o+gate_o+voice_stride*i+2]) for i in range(6)]
assert decim >= 1 and all(map(math.isfinite,delay+room+room_lp))
assert any(delay) and any(room) and any(room_lp), (delay,room,room_lp)
assert gates==[[n,1] for n in (48,52,55,59,62,67)], gates
route_ids=dict(LCUT=48,LRES=49,LMIX=50,LDEC=52,LFM=54,LDET=55,LFENV=56,LPITCH=57)
routes={n:floats(target_o+i*4,1)[0] for n,i in route_ids.items()}
print(json.dumps(dict(voice_worker_static_routes=routes,factory=factory,name=name,targets=targets,delay_decimation=decim,
                      delay_taps=delay,room_taps=room,room_feedback=room_lp,synth_gates=gates),sort_keys=True))
