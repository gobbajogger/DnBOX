import ctypes,hashlib,json,subprocess,sys,zlib
from pathlib import Path
root,proof=map(Path,sys.argv[1:3]); nm=sys.argv[3]
lib=ctypes.CDLL(str(proof/'decoder.so')); d=lib.decode
d.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t]
overall={}
for model,tag in [('pro','smk37'),('elite','smk37-elite')]:
 b=root/f'build/nightly-direct-{model}'/tag; elf=b/'x0x.elf'
 sy={}
 for line in subprocess.check_output([nm,'-nS',elf],text=True).splitlines():
  x=line.split()
  if len(x)>=3 and all(t in '0123456789abcdef' for t in x[0]):sy[x[-1]]=int(x[0],16)
 app=(b/'x0x.bin').read_bytes(); out={}
 for file,start,end in [('ramtext.bin','_boot_rt_pack','_boot_data_pack'),('data.bin','_boot_data_pack','_boot_pack_end')]:
  a,z=(sy[i]-0x02000120 for i in (start,end)); n=int.from_bytes(app[a:a+2],'little')
  raw=(b/file).read_bytes(); ck=int.from_bytes(app[a+2:a+6],'little')
  assert n<=z-a-6 and zlib.crc32(raw)==ck
  dst=ctypes.create_string_buffer(len(raw))
  assert d(app[a+6:a+6+n],n,dst,len(raw))==1 and dst.raw==raw
  out[file]=[len(raw),n,hashlib.sha256(raw).hexdigest()]
 overall[model]=out
print(json.dumps(overall,indent=2))
