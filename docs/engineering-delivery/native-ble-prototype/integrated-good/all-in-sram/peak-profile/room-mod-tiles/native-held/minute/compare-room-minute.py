#!/usr/bin/env python3
"""Compare the active minute windows on the two matched Room on/off pairs."""
import json,struct,sys,hashlib
from pathlib import Path
w=Path(sys.argv[1])
a={'control':(w/'control/all-sram-plan/exact-patched.bin').read_bytes(),
   'candidate':(w/'all-sram-plan/exact-patched.bin').read_bytes()}
out={}
for i,o in enumerate(('867-900','900-867')):
 cases={}
 for v in ('control','candidate'):
    d=w/'measure'/f'room-{v}-{o}'
    x=json.loads((d.parent/(d.name+'.json')).read_text())
    assert x['active_scored']==5170
    assert x['perf_ctl']==('4d00337f' if i else '337f4d00')
    ram=(d/'ram').read_bytes()
    sym={p[-1]:int(p[0],16) for line in (d/'symbols').read_text().splitlines() if len(p:=line.split())==3}
    def unpack(t,k):return struct.unpack_from(t,ram,sym[k]-0x1c00000)
    assert list(unpack('<2h','bass_named_preset'))==list(map(int,o.split('-')))
    assert unpack('<I','fm1_delay_code_delta')==(0,)
    base,load,limit=[sym[k] for k in ('_s1_hot_start','_s1_hot_load','_s1_hot_limit')]
    assert unpack('<I','s1_hot_delta')==((base-load)&0xffffffff,)
    assert len(a[v])==limit-base and ram[base-0x1c00000:limit-0x1c00000]==a[v]
    stage=(d.parent/(d.name+'.stage')).read_text().split()
    assert stage[:6:2]==['loader','ctl','project']
    assert hashlib.sha256((d/'run.fwsc').read_bytes()).hexdigest()==x['artifacts']['run.fwsc']
    x['terminal_readback']={'plan':unpack('<B','eng_plan')[0],
        'mask':unpack('<B','eng_c1_mask')[0],'permanent_bytes':len(a[v])}
    x['stage']=stage[:6]
    cases[v]=x
 x,y=[cases[v] for v in ('control','candidate')]
 assert x['stage']==y['stage'] and x['artifacts']['tape.txt']==y['artifacts']['tape.txt']
 out[o]={'arms':cases,'room_minus_control':{k:y[k]-x[k] for k in ('peak_us','active_failed','xruns','guard')},
  'dma_arm_delta':y['epoch']['tick']-x['epoch']['tick'],
  'scored_failures_per_bin_delta':[b['failed']-a['failed'] for a,b in zip(x['bins'],y['bins'])]}
print(json.dumps(out,indent=2))

