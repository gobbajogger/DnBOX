import os, re, subprocess, sys
from pathlib import Path
elf=Path(sys.argv[1])
root=Path(os.environ['JIELI_TOOLCHAIN'])/'pi32v2/bin'
nm=subprocess.check_output([root/'nm','-nS',elf],text=True)
r={t[-1]:int(t[0],16) for l in nm.splitlines() if len(t:=l.split()) in (3,4)}
assert r['_rt_start'] < r['_c1_start'] < r['tom_tick_mode'] < r['tom_run_generic'] < r['_c1_end']==r['_rt_end']<0x1c01800
assert r['_c1_load'] == r['_rt_load'] + r['_c1_start'] - r['_rt_start']
listing=subprocess.check_output([root/'objdump','-d','--mcpu=r3','-j','.c1_text',elf],text=True)
code=listing.split('tom_tick_mode:',1)[1]
for fn in ('bp_set','fm_tanhf','shaper','tom_reset','fm1_delay_code_delta'):
    assert '<'+fn+' :' in code, fn
assert len(re.findall(r'\bcall r\d+\b',code))==4
fixed=re.findall(r'\b(?:call|goto) -?\d+ <[^>]+: ([a-f0-9]+) >',code)
assert all(r['tom_tick_mode']<=int(a,16)<r['_c1_end'] for a in fixed),fixed
assert re.search(r'\bcall -?\d+ <tom_tick_mode : ',code)
print(f"C1 VMA {r['_c1_start']:#010x}..{r['_c1_end']:#010x}, load {r['_c1_load']:#010x}; BLE gap {0x1c01800-r['_c1_end']} B")
print("One short local tom call and four register calls to named delay-lease-aware targets.")
