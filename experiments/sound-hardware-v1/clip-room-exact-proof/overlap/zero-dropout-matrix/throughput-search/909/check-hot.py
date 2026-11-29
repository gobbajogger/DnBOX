import struct,sys,subprocess,hashlib
from pathlib import Path
elfpath, rampath = sys.argv[1:]
elf=Path(elfpath).read_bytes()
ram=Path(rampath).read_bytes()
syms={}
for line in subprocess.check_output(['nm','-S',elfpath],text=True).splitlines():
    f=line.split()
    if len(f)==4 and f[-1] in ('x0x_tanh_raw','d9_tanh_hot'):
        syms[f[-1]]=(int(f[0],16),int(f[1],16))
x,n=syms['x0x_tanh_raw']; h,m=syms['d9_tanh_hot']; assert n==m==4104
_,e_phoff,e_shoff=struct.unpack_from('<III',elf,24)
e_shentsize,e_shnum=struct.unpack_from('<HH',elf,46)
canon=None
for i in range(e_shnum):
    _,kind,flags,start,off,len_=struct.unpack_from('<6I',elf,e_shoff+i*e_shentsize)
    if kind==1 and flags&2 and start<=x and x+n<=start+len_:
        canon=elf[off+x-start:off+x-start+n];break
assert canon is not None
actual=ram[h-0x01c00000:h-0x01c00000+n]
assert actual==canon, (h, x,len(actual))
print('PASS exact native boot replica', hex(h), hex(x), n, hashlib.sha256(actual).hexdigest())
