import struct
def raw(f):return struct.unpack('<I',struct.pack('<f',f))[0]
def oracle(w):
    m=w&0x7fffffff
    if not (m<0x4f000000 or w==0xcf000000):raise ValueError(hex(w))
    if not m:return 0
    e=m>>23
    if e<127:return 0xbf800000 if w>>31 else 0
    if e>=150:return w
    unit=1<<(150-e); mask=unit-1
    return (w&~mask)+(unit if w>>31 and w&mask else 0)
def vectors():
    d={0,1,2,0x007ffffe,0x007fffff,0x00800000,0x00800001,0x4efffffe,0x4effffff}
    for e in range(158):
        for r in (0,1,0x1fffff,0x3fffff,0x7fffff):
            w=(e<<23)+r
            d.update(a for a in (w-1,w,w+1) if 0<=a<0x4f000000)
    n=71
    for _ in range(3500):
        n=(n*1664525+1013904223)&0xffffffff;d.add((n&0x7fffffff)%0x4f000000)
    words=sorted(d|{v|0x80000000 for v in d}|{0xcf000000})
    for v in (0,0x80000000,1,0x80000001,0x807fffff,0x00800000,0x80800000,0xbf7fffff,0xbf800000,0xbf800001,0x4affffff,0x4b000000,0x4b000001,0xcaffffff,0xcb000000,0xcb000001,0x4effffff,0xcf000000):assert v in words
    return words
