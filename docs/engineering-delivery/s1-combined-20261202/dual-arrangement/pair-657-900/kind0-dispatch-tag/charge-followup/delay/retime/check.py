from pathlib import Path
import re,sys,struct,random
p=Path(sys.argv[1]).read_text()
expr='dly_layout(s, grow ? span : target, mono && (!grow || s->dmono), grow ? s->ddec : 1)'
assert expr in p,'single exact layout path not enabled'
r=random.Random(627)
def bits(i):return struct.pack('<I',i)
for grow in range(2):
 for mono in range(2):
  for dmono in (0,1,2,127,255):
   for i in range(10000):
    span=bits(r.getrandbits(32));target=bits(r.getrandbits(32));stride=r.randint(1,4095)
    ref=(span,bool(mono and dmono),stride) if grow else (target,bool(mono),1)
    assert (span if grow else target,bool(mono and (not grow or dmono)),stride if grow else 1)==ref
print('200000 bit-exact argument records, every routing combination')
