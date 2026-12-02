#!/usr/bin/env python3
"""Attribute passive strict interpreter base costs for one DMA callback."""
from collections import defaultdict
from pathlib import Path
import bisect,hashlib,json,os,struct,subprocess,sys
case=Path(sys.argv[1]); elf=Path(sys.argv[2])
pin='2e160ca51aa9d1ee5f006d539ee63f5d7ffe0ba1bc23aee16dcb95b1f7758a8b'
assert hashlib.sha256(elf.read_bytes()).hexdigest()==pin
windows={'samplegroup-pro-p657-900-directpair':(14644710480,14682223712),
         'samplegroup-pro-p827-827-directpair':(14633583372,14672500812),
         'samplegroup-pro-p867-900-directpair':(14483883006,14520543153)}
expected=list(windows[case.name])
a,b=(case/n for n in ('witness-0-8500','cycle-attrib-0-8500'))
checks={}
for n in ('dac.s16le','dma.jsonl','ram.bin','flash.bin'):
    old,new=(p.joinpath(n).read_bytes() for p in (a,b))
    assert old==new,n
    checks[n]=hashlib.sha256(new).hexdigest()
ram=(b/'ram.bin').read_bytes()
symbols={}; funcs=[]
for ln in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',elf],text=True).splitlines():
    x=ln.split()
    if len(x) not in (3,4):continue
    addr=int(x[0],16); symbols[x[-1]]=addr
    if len(x)==4 and x[-2] in 'tTwW' and int(x[1],16):
        funcs.append((addr,addr+int(x[1],16),x[-1]))
funcs.sort(); starts=[x[0] for x in funcs]
load,split,hot,end=(symbols[k] for k in ('_s1_hot_load','_s1_hot_load_end','_s1_hot_start','_delay_lease_load_end'))
r=lambda name: struct.unpack_from('<I',ram,symbols[name]-0x01c00000)[0]
assert (load+r('s1_hot_delta'))&0xffffffff==hot
lease=r('fm1_delay_code_delta')
assert not lease, 'active delay requires its code lease released'
generic_ranges=[(0x200710e,0x2007264,'osc'),(0x200730e,0x2007b10,'osc'),
                (0x2007b7c,0x2007c54,'fm'),(0x2007ca6,0x2007dbc,'filter_gain')]
assert symbols['voice_run_generic']==0x020070c6, 'inline range list is exact grouped ELF only'
counts=[defaultdict(lambda:[0,0]),defaultdict(lambda:[0,0])]
ranges=[defaultdict(lambda:[0,0]),defaultdict(lambda:[0,0])]
seen=set()
for ln in (b/'run.log').open():
    if ln.startswith('dnbox-op-window,'):
        assert 'win' not in locals();win=list(map(int,ln.split(',')[1:]));continue
    if not ln.startswith('dnbox-op-cost,'):continue
    _,core,pc,n,t=ln.strip().split(',');key=int(core);pc=int(pc,16);n=int(n);t=int(t)
    assert (key,pc) not in seen and n>0 and t>=n
    seen.add((key,pc))
    if hot<=pc<hot+split-load:pc=load+pc-hot
    i=bisect.bisect_right(starts,pc)-1
    s,e,f=funcs[i] if i>=0 else (0,0,'')
    k=f if s<=pc<e else '<unmapped>'
    c=counts[key][k];c[0]+=n;c[1]+=t
    if k=='voice_run_generic':
        label=next((l for lo,hi,l in generic_ranges if lo<=pc<hi),'rest_generic')
        c=ranges[key][label];c[0]+=n;c[1]+=t
assert 'win' in locals() and win[:2]==expected and win[2]==len(seen)
assert all(x['voice_run_generic'][0]>0 for x in counts)
def view(d):
    return dict(sorted(((k,dict(instructions=n,eighth_cycles=t,model_us=round(t/2880,4))) for k,(n,t) in d.items()),key=lambda x:-x[1]['eighth_cycles']))
print(json.dumps(dict(case=case.name,window=win,parity=checks,
                      functions=[view(d) for d in counts],generic=[view(d) for d in ranges]),indent=2))
