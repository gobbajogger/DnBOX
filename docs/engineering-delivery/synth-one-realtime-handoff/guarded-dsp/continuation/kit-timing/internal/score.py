"""Score PC counters by linked function, remapping SRAM copies to their XIP symbol."""
import sys,re,bisect,struct,collections,json,subprocess
from pathlib import Path
elf,prof,ram,ref=sys.argv[1:]
raw=Path(ram).read_bytes(); base=Path(ref).read_bytes()
sym={}; spans=[]
for line in subprocess.check_output(['nm','-nS',elf],text=True).splitlines():
 p=line.split()
 if len(p)==3:sym[p[-1]]=int(p[0],16)
 if len(p)==4:
  a,n,t,k=p; sym[k]=int(a,16)
  if t.lower()=='t':
   start,length=int(a,16),int(n,16)
   if length:spans.append((start,start+length,k))
a=sym['_s1_hot_start']; lo=sym['_s1_hot_load']; hi=sym['_s1_hot_load_end']
delta,=struct.unpack_from('<i',raw,sym['s1_hot_delta']-0x1c00000)
assert delta==a-lo
spans.sort(); starts=[z[0] for z in spans]
def name(ip):
 if a<=ip<a+hi-lo: ip-=delta
 j=bisect.bisect_right(starts,ip)-1
 if j>=0 and spans[j][0]<=ip<spans[j][1]:return spans[j][2]
 return '<unknown>'
c=collections.defaultdict(collections.Counter)
for row in Path(prof).read_text().splitlines():
 core,pc,m=row.split()
 if core in ('0','1','m0','m1'):c[core][name(int(pc,16))]+=int(m)
r={k:{'whole_window_pc_count':sum(v.values()),'focused':{n:v[n] for n in ('d9_emit_block','body_wait','d9_render','d9_tom_sweep_three','d8_render','voice_run_prepared_edge','voice_run_prepared','split_upper')},'top_20':v.most_common(20)} for k,v in c.items()}
ds=[i for i,(x,y) in enumerate(zip(raw,base)) if x!=y]
r['ram_diff']={'count':len(ds),'head_offsets_hex':[hex(i) for i in ds[:25]]}
print(json.dumps(r,indent=2))
