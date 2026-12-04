import sys, struct as s, zlib, hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'base/tools'))
import add_ctl as a
import fm1pkg_make as pm
def parts(raw):
    _, data = a.logical_of(raw)
    hdr=bytearray(data[:64])
    pm.enc(hdr,0,64)
    n=s.unpack_from('<H',hdr,8)[0]
    items={}
    for i in range(n):
        ent=bytearray(data[64+80*i:64+80*(i+1)])
        pm.enc(ent,0,80)
        typ,idx,crc,noise,off,size,pad=s.unpack_from('<HHHHIII',ent)
        b=bytes(data[off:off+size])
        assert idx==i and len(b)==size and pm.crc16(b)==crc
        items[typ]=b
    return items
def sha(x): return hashlib.sha256(x).hexdigest()
raw=Path(sys.argv[1]).read_bytes()
obj=Path(sys.argv[2]).read_bytes()
out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
pub=(root/'fixture/published-pro.fwsc').read_bytes()
p=parts(raw); q=parts(pub)
import os
if os.environ.get("DNBOX_STAGE_NATIVE")=="1":
    assert a.controller_of(a.logical_of(raw)[1]) is None
    ctl=b""
else:
    ctl=a.controller_of(a.logical_of(pub)[1]); assert ctl
    raw=a.add(raw,ctl); p=parts(raw)
    assert a.controller_of(a.logical_of(raw)[1])==ctl
nor=bytearray(b'\xff'*0x100000)
def put(at,x):
    assert at+len(x)<=len(nor) and nor[at:at+len(x)]==b'\xff'*len(x)
    nor[at:at+len(x)]=x
put(0,p[0])
for t,at in {101:0xad000,102:0xfe000,103:0xb9000}.items():
    if t in p: put(at,p[t])
for t,at in {104:0xe3000,105:0xd2000,106:0xc2000,107:0xd6000}.items():
    put(at,q[t])
put(0xaf000,b'SMK37DATAX0X\0\0\0\0')
pos=0
for i in range(7):
    n=s.unpack_from("<I",obj,pos)[0]; pos+=4
    blob=obj[pos:pos+n]; pos+=n
    assert len(blob)==n and n<7936
    if n:
        addr=0x9d000+i*8192
        h=s.pack('<IHH5I',0x30583058,i,0,1,n,zlib.crc32(blob),0xffffffff,0xffffffff)
        put(addr,h+s.pack('<I',zlib.crc32(h)))
        put(addr+256,blob)
assert pos==len(obj)
(out/'run.fwsc').write_bytes(raw)
(out/'flash.bin').write_bytes(nor)
print('loader',sha(p[100]), 'ctl',sha(ctl),'project',sha(obj),'input',sha(nor))
