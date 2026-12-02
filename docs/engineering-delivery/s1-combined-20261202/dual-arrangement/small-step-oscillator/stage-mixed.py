from pathlib import Path
import struct,sys,zlib,hashlib
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'src/tools'))
import add_ctl as a,fm1pkg_make as pm
from fm1_rescue import package_flash_image
def parse(raw):
 _,logical=a.logical_of(raw)
 h=a._dec(logical[:64]); n=struct.unpack_from('<H',h,8)[0]
 result={}
 for i in range(n):
  e=a._dec(logical[64+i*80:144+i*80])
  typ=struct.unpack_from('<H',e)[0]; off,count=struct.unpack_from('<II',e,8)
  blob=bytes(logical[off:off+count])
  assert pm.crc16(blob)==struct.unpack_from('<H',e,4)[0]
  result[typ]=blob
 return logical,result
pins = {
 'elite':'3be2748e4581aa9fdee48023e63d8aae00942ef2de01b142cbf385dec17f0532',
 'pro':'4d4b567a01a190a3fcdc8fe922fc52180477b213c68154ea720a86ecef711345',
}
for model,tag in [('elite','smk37-elite'),('pro','smk37')]:
 package=(root/f'{model}-published.fwsc').read_bytes()
 assert hashlib.sha256(package).hexdigest()==pins[model]
 lp,p=parse(package)
 pack=(p[104]+p[105])[:85380]
 assert hashlib.sha256(pack).hexdigest()=='d5e003e878ab46d6051d6cff16be557fbdfde7fccaa9255e4217bb5ffb51fa43'
 if not (root/'s1-906.pack').exists(): (root/'s1-906.pack').write_bytes(pack)
 if sys.argv[1]=='extract' or model!=sys.argv[3]:continue
 cfg=sys.argv[2]; build=root/cfg/'build'/f'nightly-direct-{model}'
 raw=a.add((build/f'x0x-{tag}.fwsc').read_bytes(),a.controller_of(lp))
 _,d=parse(raw)
 assert len(d[103])==8192
 for projectfile in sorted((root/'inputs').glob('*chi*.objects')):
  out=root/f'{cfg}-{model}-{projectfile.stem}'; out.mkdir(exist_ok=True)
  (out/'run.fwsc').write_bytes(raw)
  nor=bytearray(b'\xff'*1048576)
  flash=package_flash_image(raw)
  nor[:len(flash)]=flash
  for off,blob in [(0xad000,d[101]),(0xb9000,d[103]),(0xe3000,p[104]),(0xd2000,p[105]),(0xc2000,p[106]),(0xd6000,p[107]),(0xaf000,b'SMK37DATAX0X\0\0\0\0')]:nor[off:off+len(blob)]=blob
  data=projectfile.read_bytes();p0=0
  for i in range(7):
   n=struct.unpack_from('<I',data,p0)[0];p0+=4
   blob=data[p0:p0+n];p0+=n; assert n<=3840
   if n:
    o=0x9d000+i*8192
    h=struct.pack('<IHH5I',0x30583058,i,0,1,n,zlib.crc32(blob),0xffffffff,0xffffffff)
    nor[o:o+32]=h+struct.pack('<I',zlib.crc32(h))
    nor[o+256:o+256+n]=blob
  assert p0==len(data)
  (out/'flash.bin').write_bytes(nor)
