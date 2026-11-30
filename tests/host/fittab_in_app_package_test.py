from pathlib import Path
import struct,sys,zlib
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from fm1pkg_make import enc,sfc
for path in sys.argv[1:]:
 r=Path(path).read_bytes(); j=20
 while r[j*48+47]==0x7d:j+=1
 l=b''.join(r[i*48:i*48+47] for i in range(j))+r[j*48:]
 h=bytearray(l[64:144]); enc(h,0,80)
 typ,_,_,_,p,n=struct.unpack_from('<HHHHII',h)
 assert typ==0 and n==0x9D000
 f=bytearray(l[p:p+n])
 at=0x9BE00
 sfc(f,at,0x1000,0x4000,0x980F)
 o=at+0x580
 assert f[o:o+4]==b'FTR1','boot tables are not in flash.bin'
 length,crc,ident=struct.unpack_from('<III',f,o+4)
 assert length==2485 and crc==ident==zlib.crc32(f[o+16:o+16+length])
 print(f'{path}: whole boot table included and CRC verified')
