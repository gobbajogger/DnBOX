import gzip,hashlib,json,re,struct,sys
from pathlib import Path
from census import span_ok
base=0x1c61e88-0x1c00000
offset=tuple(int(x) for x in re.findall(r'\.long\s+(\d+)',Path('offset.s').read_text()))
stride,vsize,e,program,vstart,tag,frac,mode,phase,step,kc,stage,root=offset
assert (stride,vsize,e)==(5344,184,0)
for f in sys.argv[1:]:
 blob=gzip.decompress(Path(f).read_bytes())
 print(Path(f).parents[1].name,hashlib.sha256(blob).hexdigest())
 for lane in range(2):
  i=base+lane*stride
  num=struct.unpack_from('<H',blob,i+program)[0]
  cmd=struct.unpack_from('<I',blob,i+mode)[0]
  tags=struct.unpack_from('<ii',blob,i+tag)
  fs=struct.unpack_from('<ff',blob,i+frac)
  if num>905: print('out of scope',num); continue
  records=[]
  for vi in range(6):
   j=i+vstart+vi*vsize
   p=struct.unpack_from('<II',blob,j+phase)
   s=struct.unpack_from('<II',blob,j+step)
   c=struct.unpack_from('<i',blob,j+kc)[0]
   note,env_stage=struct.unpack_from('<bb',blob,j+root)
   if not env_stage: continue
   assert 0<=c<=16 and 1<=env_stage<=3
   counts=[]
   for o in range(2):
    k=0 if tags[o]==7 else tags[o]>>1
    assert k in (0,1,2)
    counts.append(0 if not cmd&2 else max((x for x in range(1,c) if span_ok(p[o],s[o],k,fs[o]>0,x)), default=0))
   records.append(dict(note=note,env_stage=env_stage,kc=c,phase=p,step=s,quiet_before_refresh=counts))
  print(json.dumps(dict(preset=num+1,count=len(records),tags=tags,frac=fs,mode=hex(cmd), band_limited=bool(cmd&2), voices=records)))
