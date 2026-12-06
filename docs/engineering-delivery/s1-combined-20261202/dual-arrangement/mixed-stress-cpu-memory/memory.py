"""Read linked allocation and conservative written-stack extents, not a min-SP trace."""
import gzip,json,os,struct,subprocess,sys
from pathlib import Path
elf, root=map(Path,sys.argv[1:3])
sy={}
for l in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',elf],text=True).splitlines():
 f=l.split()
 if len(f) in (3,4):
  sy[f[-1]]=(int(f[0],16),int(f[1],16) if len(f)==4 else None)
raw=gzip.decompress((root/'run/ram.bin.gz').read_bytes()); assert len(raw)==1048576
def region(lo,hi):
 a,b=sy[lo][0],sy[hi][0]
 assert a<=b and 0<=a-0x1c00000<=b-0x1c00000<=len(raw)
 return raw[a-0x1c00000:b-0x1c00000]
def watermark(lo,hi,fill):
 b=region(lo,hi); marker=struct.pack('<I',fill)
 words=list(struct.iter_unpack('<I',b)); marker_total=sum(x[0]==fill for x in words)
 first=next((i*4 for i,x in enumerate(words) if x[0]!=fill),len(b))
 assert marker_total>0
 return dict(reserved_bytes=len(b),touched_extent_lower_bound_bytes=len(b)-first,
             untouched_prefix_bytes=first,marker_words=marker_total)
pool=sy['_pool_end'][0]-sy['_pool_start'][0]
s1=sy['original_bass'][1]
assert s1==10688
print(json.dumps(dict(c1_user=watermark('_c1_ustack','_c1_ustack_top',0x43314d4b),
 c0_irq=watermark('_sstack_lo','_sstack_top',0x49525153),
 c0_user_reserved=len(region('_ustack_lo','_ustack_top')),
 c1_supervisor_reserved=len(region('_c1_sstack','_c1_sstack_top')),
 pool_static_bytes=pool,pool_raw_free_bytes=132864-pool,pool_margin_above_8192=132864-pool-8192,
 certified_live_bytes=None,xpool_reserved=len(region('_xpool_start','_xpool_end')),two_bass_resident_bytes=s1),indent=2))
