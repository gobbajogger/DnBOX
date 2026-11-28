#!/usr/bin/env python3
import json
import pathlib
import struct
import subprocess
import sys

elf, directory = map(pathlib.Path,sys.argv[1:3])
symbols = {}
for s in subprocess.run(['nm','-S',str(elf)],capture_output=True,text=True,check=True).stdout.splitlines():
    cols=s.split()
    if len(cols)==4:
        a,size,_,name=cols
        symbols[name]=int(a,16),int(size,16)
ram=(directory/'ram.bin').read_bytes()
def values(name,n=None):
    a,size=symbols[name]
    a-=0x01c00000
    assert n is None or n*4<=size
    return struct.unpack_from('<'+'I'*(n or size//4),ram,a)
def byte(name):
    a,_=symbols[name]
    return ram[a-0x01c00000]
dbg=values('x0x_dbg',13)
assert dbg[0]==0x44424731
watch=values('fm1_t5w',22)
assert watch[0]==0x54355731
out={
 'audio': dict(zip(['halves','peak_us','nested_to_shot','in_audio','parity_late','t5_irqs'],dbg[1:7])),
 'watch': {'calls_including_non_nested':watch[2],'last_stage':watch[3],'repair_hits':watch[9],
            'armed_at_shot':byte('fm1_t5w_arm'),'limit_open_at_shot':byte('fm1_t5w_armed'),
            'c0_ready':byte('ble_c0_ready') if 'ble_c0_ready' in symbols else None,
            'ble_dead':byte('ble_dead') if 'ble_dead' in symbols else None},
}
if 'dn_tmr_profile' in symbols:
    p=values('dn_tmr_profile',29)
    assert p[0]==0x544d5231 and p[1] in (0,1) and p[2]==dbg[1]
    assert p[8]==dbg[2]
    out['instrumented']={'split':bool(p[1]), 'finished_blocks':p[2]}
    def times(q):
        k,t,scan,guard,arm=q
        assert arm<=k and scan+guard<=t
        if not p[1]:
            assert scan==guard==0
        return {'nested':k,'armed':arm,'c_handler_us':round(t/24,3),
                'scan_us':round(scan/24,3) if p[1] else None,
                'watch_us':round(guard/24,3) if p[1] else None}
    out['instrumented']['all_completed'] = times(p[3:8])
    for i,name in ((8,'worst_render'),(15,'highest_nested_timer'),(22,'last_completed')):
        us,o=p[i:i+2]
        out['instrumented'][name]={'render_us':us,'ordinal':o,**times(p[i+2:i+7])}
print(json.dumps(out,indent=2,sort_keys=True))
