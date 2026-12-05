"""Exclusive charged-PC accounting for explicit generic-kernel stack operations."""
import argparse
import gzip
import hashlib
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

PIN="a7af6352fb77f064e83edb283b4e2efb4df67c87b59a97f49e20f867f017a01a"
LOW=0x020070c6
HIGH=LOW+0xca2
XIP=0x02000180
HOT=0x01c08000
HOT_LAST=HOT+(0x0200c974-XIP)
def classify(op):
    if op is None or "unknown instruction" in op:return "unknown"
    if re.search(r'\bsp\s*[+-]=|\[--sp\]|\[sp\+\+\]',op):return "stack_frame_or_save_restore"
    if re.search(r'\[sp(?:\+|\]|-)',op):return "explicit_stack_slots"
    return "other"
def normalize(pc):
    return pc-HOT+XIP if HOT<=pc<HOT_LAST else pc
def read_ops(dis):
    result={}
    for line in dis.splitlines():
        m=re.match(r'^\s*([0-9a-f]+):\s+(?:[0-9a-f]{2}\s+)+(.+)$',line)
        if m: result[int(m[1],16)]=m[2].strip()
    return result
def main():
    p=argparse.ArgumentParser()
    for k in ('log','elf','objdump','window'):p.add_argument(k,type=Path)
    a=p.parse_args()
    with a.elf.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==PIN
    win=json.loads(a.window.read_text())['failed']
    expected=[win['start_tick'],win['close_tick']]
    assert win['frames']==512 and win['post_close_xrun']
    dd=subprocess.check_output([a.objdump,'-d',f'--start-address={hex(LOW)}',f'--stop-address={hex(HIGH)}',a.elf],text=True)
    ops=read_ops(dd); seen=set(); found=[]
    tally=[defaultdict(lambda:[0,0]),defaultdict(lambda:[0,0])]
    op=gzip.open if a.log.suffix=='.gz' else open
    with op(a.log,'rt') as f:
        for line in f:
            if line.startswith('dnbox-op-window,'):
                found.append([int(x) for x in line.strip().split(',')[1:]])
            if not line.startswith('dnbox-op-cost,'):continue
            _,c,pc,n,t=line.strip().split(',')
            c,pc,n,t=int(c),int(pc,16),int(n),int(t)
            assert c in (0,1) and (c,pc) not in seen and t>=n>0
            seen.add((c,pc))
            pc=normalize(pc)
            if not LOW<=pc<HIGH:continue
            k=classify(ops.get(pc))
            tally[c][k][0]+=n;tally[c][k][1]+=t
    assert found==[expected+[len(seen)]] and all(sum(x[0] for x in m.values())>0 for m in tally)
    print(json.dumps(dict(scope="strict cost-model only; upper bound on explicit stack traffic, not proven removable",
      window=expected,each_core=[{k:{'count':n,'ticks':t,'us':round(t/2880,3)} for k,(n,t) in g.items()} for g in tally]),indent=2))
if __name__=='__main__':main()
