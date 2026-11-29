"""Extend existing service-observer timing.map with verified layout watches."""
import argparse
from pathlib import Path
import re, subprocess

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('elf',type=Path)
p.add_argument('layout_s',type=Path,help='matching target assembly for work-layout.c')
p.add_argument('--first-ms',type=int,default=5200)
p.add_argument('--last-ms',type=int,default=8000)
a=p.parse_args()
s={}
for row in subprocess.check_output(['nm','-S',str(a.elf)],text=True).splitlines():
    p=row.split()
    if len(p)==4:
        s[p[-1]]=int(p[0],16),int(p[1],16)
desc=a.layout_s.read_text().partition('worker_trace_layout:')[2].partition('.size')[0]
total,sz,off,l,r,c,tile,span=map(int,re.findall(r'^\s*\.long\s+(\d+)\b',desc,re.M))
assert 0<sz<=total==5120 and all(x%4==0 and x+4<=sz for x in (l,r,c))
assert len({l,r,c})==3 and span<=256 and tile in (8,16)
mb,mbsize=s['fm1_c1_mb']
assert mbsize==128
wb,wbsize=s['original_workspace_b']
assert wbsize==total
d,dbgsize=s['x0x_dbg']
assert dbgsize==52
print(f'ms {a.first_ms} {a.last_ms}')
for name,v in [('audio',d+16),('mb_fn',mb+8),('mb_job',mb),('mb_done',mb+68),
               ('work_len',wb+off+l),('work_ready',wb+off+r),('work_released',wb+off+c)]:
    print(f'store {v:08x} {name}')
for sym,label in [('eng_peer_chicago_frames','chicago'),('eng_peer_chicago_rollbacks','rollback')]:
    if sym in s: print(f'store {s[sym][0]:08x} {label}')
if 'split_upper' in s:
    print(f'# checker --split-fn {s["split_upper"][0]:#x} --tile {tile} --span {span}; adjust split fn for any dispatch relocation')
