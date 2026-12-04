#!/usr/bin/env python3
from verify import *
from collections import Counter
import subprocess
from linegroups import tables, voice_group
order,nm,objdump=sys.argv[1:]
report=stage(order)
x=report['peak']
b=root/'runs'/('base-'+order)
o=root/'runs'/('cost-'+order)
log=comparable(b,o)
elf=root/'base/build/native-cost/smk37/x0x.elf'
def tool(*a):
    return subprocess.run(a,check=True,text=True,capture_output=True).stdout
fmap={}; syms={}
for ln in tool(nm,'-S',str(elf)).splitlines():
    p=ln.split()
    if len(p)<3:continue
    pc=int(p[0],16);name=p[-1];syms[name]=pc
    if len(p)==4 and p[-2].lower()=='t':
        size=int(p[1],16)
        if size:fmap[name]=(pc,pc+size)
tracked=('voice_run_generic','osc_pair','shape_morph','s1u_sin','s1c_render','d9_render','d8_render','finish_room_span','phaser_ch','plat_cpu2_wait')
require(all(k in fmap for k in ('voice_run_generic','osc_pair','shape_morph','s1u_sin','s1c_render')),'Missing exact DSP function sizes')
def code_address(pc):
    p=(pc-x['hot'])&0xffffffff
    if x['hot'] and syms['_s1_hot_load']<=p<syms['_s1_hot_load_end']:return p
    return pc
assembly=tool(objdump,'-d',str(elf))
lines={}
for ln in assembly.splitlines():
    m=re.match(r'^\s*([0-9a-f]+):\s+(?:[0-9a-f]{2}\s+)+(.*)$',ln)
    if m:lines[int(m[1],16)]=m[2].strip()
costs=[Counter(),Counter()]
line_buckets=[Counter(),Counter()]
debug=root/'base/build/native-lines/smk37/x0x.elf'
line_status='available' if debug.is_file() else 'missing debug ELF'
lookup=None
if debug.is_file():
    try:
        lookup=tables(elf,debug,{k:fmap[k] for k in ('voice_run_generic','osc_pair','shape_morph')})
        if lookup is None:line_status='no DWARF rows'
    except ValueError as e:
        line_status=str(e)

entries=[Counter(),Counter()]
base=[0,0]
cost_rows=0; hdr=None; used=set()
for l in log:
    if l.startswith('dnbox-op-window,'):
        require(hdr is None,'Duplicate op-window header')
        hdr=tuple(map(int,l.split(',')[1:]))
        continue
    if not l.startswith('dnbox-op-cost,'): continue
    _,c,pc,n,t=l.split(',')
    c,pc,n,t=int(c),int(pc,16),int(n),int(t)
    require(c in (0,1) and n>0 and t>=n and (c,pc) not in used,'Invalid operation row')
    used.add((c,pc));cost_rows+=1;base[c]+=t
    p=code_address(pc)
    for k in tracked:
        if k not in fmap:continue
        lo,hi=fmap[k]
        if not lo<=p<hi:continue
        costs[c][k]+=t
        if p==lo:entries[c][k]+=n
        if k=='voice_run_generic' and lookup:line_buckets[c][voice_group(lookup(p,k))]+=t
        src=lines.get(p,'')
        if re.search(r'\[sp(?:\s*\+|\])',src):costs[c][k+'.direct_stack']+=t
        elif '[--sp]' in src or '[sp++]' in src:costs[c][k+'.push_pop']+=t
        elif 'goto ' in src or 'call ' in src:costs[c][k+'.explicit_transfer']+=t
        if not src or 'unknown instruction' in src:costs[c][k+'.unclassified']+=t
        break
require(hdr==(x['lo'],x['hi'],cost_rows) and cost_rows>4000,'Incomplete op cost capture')
for c in (0,1):
    require(costs[c]['voice_run_generic']>0 and costs[c]['osc_pair']>0,'Missing held DSP charge on a core')
unit=report['ticks_per_us']
# Op charges are expressed in eighth-cycles; actual stage clock may be 16 ticks/cycle.
denom=2880
report.update(elf_sha256=sha(elf.read_bytes()),cost_rows=cost_rows,
              modeled_core_base_us=[round(t/denom,3) for t in base],
              modeled_tracked_us=[{k:round(v/denom,3) for k,v in sorted(c.items())} for c in costs],
              debug_line_mapping=line_status,
              voice_source_class_us=[{k:round(v/denom,3) for k,v in sorted(c.items())} for c in line_buckets],
              tracked_entries=[dict(c) for c in entries],symbol_bounds={k:list(fmap[k]) for k in tracked if k in fmap})
print(json.dumps(report,indent=2))
