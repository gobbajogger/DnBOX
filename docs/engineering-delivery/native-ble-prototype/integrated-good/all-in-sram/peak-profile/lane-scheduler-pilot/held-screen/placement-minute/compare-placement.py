#!/usr/bin/env python3
"""Verify placement minute: same image, mirrored per-preset performance, separate timing gates."""
import hashlib,json,struct,sys
from pathlib import Path
w=Path(sys.argv[1])
a=Path(sys.argv[2]).read_bytes()
ids=['867-900','900-867']
cases={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for i,o in enumerate(ids):
    d=w/f'placement-{o}'
    x=json.loads((w/f'placement-{o}.json').read_text())
    assert x['active_scored']==5170
    assert x['perf_ctl']==('4d00337f' if i else '337f4d00')
    ram=(d/'ram').read_bytes()
    sym={p[-1]:int(p[0],16) for line in (d/'symbols').read_text().splitlines() if len(p:=line.split())==3}
    def unpack(t,k):
        return struct.unpack_from(t,ram,sym[k]-0x1c00000)
    named=unpack('<2h','bass_named_preset')
    assert list(named)==list(map(int,o.split('-'))),named
    assert unpack('<I','fm1_delay_code_delta')==(0,)
    base,load,limit=[sym[k] for k in ('_s1_hot_start','_s1_hot_load','_s1_hot_limit')]
    assert unpack('<I','s1_hot_delta')==((base-load)&0xffffffff,)
    assert limit-base==36932 and len(a)==limit-base and ram[base-0x1c00000:limit-0x1c00000]==a
    stage=(w/f'placement-{o}.stage').read_text().split()
    assert stage[:6:2]==['loader','ctl','project']
    assert sha(d/'run.fwsc')==x['artifacts']['run.fwsc']
    x['midi_history']=['original','mirror'][i]
    x['terminal_readback']={'plan':unpack('<B','eng_plan')[0],
        'mask':unpack('<B','eng_c1_mask')[0],'job_ticks_per_256':unpack('<5I','eng_job_cost'),
        'preset_indices':named,'permanent_bytes':len(a)}
    x['stage']=stage[:6]
    cases[o]=x
x,y=[cases[o] for o in ids]
assert x['stage'][:4]==y['stage'][:4] and x['artifacts']['run.fwsc']==y['artifacts']['run.fwsc']
assert x['artifacts']['tape.txt']=='76ad23e7a61bf438c0e39b177d47b533e961270308f8a65023850b928bf1b2be'
assert y['artifacts']['tape.txt']=='f09d3ffe6adb55b1d1bac2ba3f8d10ed7a54d26856cb1673182c2de3108baebb'
print(json.dumps({'arms':cases,'mirrored_minus_original':{k:y[k]-x[k] for k in ('peak_us','active_failed','xruns','guard')},
  'dma_arm_delta':y['epoch']['tick']-x['epoch']['tick'],'scored_failures_per_bin_delta':[b['failed']-a['failed'] for a,b in zip(x['bins'],y['bins'])]},indent=2))

