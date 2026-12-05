import sys
from pathlib import Path
p=Path(sys.argv[1])
s={x[-1]:int(x[0],16) for l in p.read_text().splitlines() if len(x:=l.split())==3}
v=[(s['x0x_dbg']+16,4)]
v.extend((s[n],w) for n,w in [('eng_c1_mask',1),('eng_c1_next',1),('eng_plan',1),('eng_stage',4),('eng_job_arg',4),('eng_fx_done',4)])
v.extend((s['eng_job_cost']+4*i,4) for i in range(5))
if 'eng_job_mix_cost' in s:
    v.extend((s['eng_job_mix_cost']+4*i,4) for i in range(5))
print(','.join(f'{a:x}:{b}' for a,b in v))
