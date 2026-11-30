# SPDX-License-Identifier: GPL-3.0-only
import ctypes as C
from pathlib import Path
import struct,sys
from zlib import crc32
p=Path(sys.argv[1])
image=(p/'pack.private').read_bytes()
assert image[:4]==b'S1PK' and len(image)==85380
assert crc32(image[32:])==struct.unpack_from('<I',image,16)[0]
raw=(p/'roundtrip.expect').read_bytes()
checks=[]; k=0
while k<len(raw):
 length=raw[k];n=raw[k+1:k+1+length]
 count=struct.unpack_from('<I',raw,k+1+length)[0]
 start=k+5+length;k=start+count*8
 checks.append((n,count,raw[start:k]))
assert len(checks)==906 and all(x[1]==144 for x in checks)
dll=C.CDLL(str(Path('s1split.so').resolve()))
emit=C.CFUNCTYPE(None,C.c_void_p,C.c_uint,C.c_float)
dll.s1pack_read_split.argtypes=[C.c_void_p,C.c_uint32,C.c_void_p,C.c_uint,C.c_void_p,emit,C.c_void_p]
for split in (4096,16384,49152,65536,73728,81920):
 a=C.create_string_buffer(image[:split]);b=C.create_string_buffer(image[split:])
 assert a.raw[:-1]+b.raw[:-1]==image
 for i,(name,count,bl) in enumerate(checks):
  out=C.create_string_buffer(48); words=bytearray()
  @emit
  def write(_,field,f):words.extend(struct.pack('<If',field,f))
  got=dll.s1pack_read_split(a,split,b,i,out,write,None)
  assert got==count and out.value==name and words==bl,(split,i)
 print(f'PASS split at {split}: {len(checks)} names and 130464 ordered parameter words',flush=True)
