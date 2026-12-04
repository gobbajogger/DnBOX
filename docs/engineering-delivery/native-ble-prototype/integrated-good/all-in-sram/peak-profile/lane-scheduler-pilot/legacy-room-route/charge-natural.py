"""Symbol attribution for sampled wall time, not an instruction count or a release test."""
from collections import Counter
import bisect, json, re, struct, sys
from pathlib import Path
p=Path(sys.argv[1])
sy={}; t={}
for line in (p/'symbols').read_text().splitlines():
    fs=line.split()
    if len(fs)==4 and re.fullmatch('[0-9a-f]{8}',fs[0]):
        a,n=map(lambda z:int(z,16),fs[:2]); kind,name=fs[-2:]
        sy[name]=(a,n,kind)
        if n and kind.lower()=='t' and name!="_start":
            t[a]=(n,name)
ram=(p/'ram').read_bytes()
def u(name): return struct.unpack_from('<I',ram,sy[name][0]-0x1c00000)[0]
hot=u('s1_hot_delta')
delay=u('fm1_delay_code_delta')
lo,hi=sy['_s1_hot_start'][0],sy['_s1_hot_limit'][0]
src=sy['_s1_hot_load'][0]
assert hot==0 or (lo-src)&0xffffffff==hot
lease_names=('_delay_code_start','_delay_code_end','_delay_code_load')
if delay:
    assert all(n in sy for n in lease_names), [n for n in sy if 'delay' in n and not sy[n][1]]
    dlo,dhi,dload=[sy[n][0] for n in lease_names]
    assert (dlo-dload)&0xffffffff==delay
else: dlo=dhi=0
starts=sorted(t)
def symbol(pc):
    if hot and lo<=pc<hi: pc=(pc-hot)&0xffffffff
    elif delay and dlo<=pc<dhi: pc=(pc-delay)&0xffffffff
    at=bisect.bisect_right(starts,pc)-1
    if at<0: return 'unmapped'
    a=starts[at]; n,name=t[a]
    return name if pc<a+n else 'unmapped'
c=[Counter(),Counter()]
for line in (p/'pc.tsv').read_text().splitlines():
    who,at,n=line.split()
    if who.startswith('m'): continue
    c[int(who)][symbol(int(at,16))]+=int(n)
assert all(sum(x.values())>1e5 for x in c)
def mst(n):return round(n*64/2880000,4)
data={}
for i,v in enumerate(c):
    waits={k:n for k,n in v.items() if re.search(r'(plat_cpu2_wait|plat_cpu2_busy|plat_cpu2_sync|stage_wait|fm1_cpu1_wait)',k)}
    data[str(i)]={'sampled_wall_ms':mst(sum(v.values())),'named_wait_sync_ms':mst(sum(waits.values())),'unmapped_ms':mst(v['unmapped']),
                  'top_ms':{k:mst(n) for k,n in v.most_common(24)},'named_wait_sync_functions_ms':{k:mst(n) for k,n in waits.items()}}
route=Counter()
a=sy['eng_c1_mask'][0]
for ln in (p/'route.trace').read_text().splitlines():
    tick,addr,w,v=ln.split()
    if int(addr,16)==a and 9129*2880000<=int(tick)<9164*2880000:
        route[int(v,16)]+=1
print(json.dumps({'order':p.name,'core':data,'natural_route':route,'permanent_offset':hex(hot),'lease_offset':hex(delay)},indent=2))
