"""Map verified late instruction occurrences / base costs; never treat them as wall time."""
import argparse, bisect, collections, gzip, hashlib, json, re, struct, subprocess
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('nm')
p.add_argument('elf',type=Path)
p.add_argument('canonical',type=Path)
p.add_argument('observed',type=Path)
p.add_argument('kind',choices=('pc','op'))
a=p.parse_args()
name='pc.log' if a.kind=='pc' else 'op.log'
log=a.observed/'run'/name
canonical=json.loads((a.canonical/'score.json').read_text())
assert (a.observed/'score.json').read_bytes()==(a.canonical/'score.json').read_bytes()
assert hashlib.sha256(a.elf.read_bytes()).hexdigest()==canonical['elf']
dup={Path(file).name:sha for line in (a.observed/'exact-duplicates.sha').read_text().splitlines()
     for sha,file in [line.split(maxsplit=1)]}
for file,key in (('ram.bin','ram_sha'),('flash.bin','nor_sha'),('dma.jsonl','dma_sha'),('dac.s16le','pcm')):
    assert dup[file]==canonical[key]
assert dup[name]==hashlib.sha256(log.read_bytes()).hexdigest()
ram=gzip.decompress((a.canonical/'run'/'ram.bin.gz').read_bytes())
symbols={}; fun={}
for line in subprocess.check_output([a.nm,'-nS',a.elf],text=True).splitlines():
    x=line.split()
    if len(x) not in (3,4):continue
    start=int(x[0],16)
    symbols[x[-1]]=start
    if len(x)==4 and x[-2] in 'TtWw' and (n:=int(x[1],16)):
        if start not in fun or n>fun[start][0]:fun[start]=(n,x[-1])
hot,load,end=(symbols[k] for k in ('_s1_hot_start','_s1_hot_load','_s1_hot_load_end'))
def reg(k): return struct.unpack_from('<I',ram,symbols[k]-0x01c00000)[0]
assert (load+reg('s1_hot_delta'))&0xffffffff==hot
assert not reg('fm1_delay_code_delta'), 'This replay expects no transient delay code alias'
starts=sorted(fun)
def map_pc(pc):
    if 0x02087000<=pc<0x02097000:return 'BLE controller XIP'
    if hot<=pc<hot+end-load:pc+=load-hot
    i=bisect.bisect_right(starts,pc)-1
    if i>=0:
        s=starts[i]; n,k=fun[s]
        if pc<s+n:return k
    return 'unmapped'
window_marker='dnbox-pc-count-window' if a.kind=='pc' else 'dnbox-op-window'
data_marker='dnbox-pc-count' if a.kind=='pc' else 'dnbox-op-cost'
rows={}; window=None
for ln in log.open():
    f=ln.strip().split(',')
    if f[0]==window_marker:
        assert window is None
        window=list(map(int,f[1:]))
    if f[0]==data_marker:
        core,pc,n=int(f[1]),int(f[2],16),int(f[3])
        assert core in (0,1) and (core,pc) not in rows and n>0
        cost=int(f[4]) if a.kind=='op' else 0
        assert not cost or cost>=n
        rows[core,pc]=(n,cost)
assert window==[38776637774,38876907854,len(rows)]
by=[[collections.Counter(),collections.Counter()] for _ in range(2)]
for (core,pc),(n,cost) in rows.items():
    label=map_pc(pc);by[core][0][label]+=n;by[core][1][label]+=cost
for instr,_ in by:assert instr['voice_run_generic']>0
out={'window':window,'kind':a.kind,'canonical_hashes':dup,
     'core':[{'instructions':dict(n.most_common()),**({'base_cost_eighth_cycles':dict(c.most_common())} if a.kind=='op' else {})} for n,c in by],
     'execution_alias':{'start':hot,'load':load,'load_end':end}}
print(json.dumps(out,indent=2,sort_keys=True))
