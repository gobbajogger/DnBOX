import collections, pathlib, struct, sys
for path in sys.argv[1:]:
    b=pathlib.Path(path).read_bytes()
    print(pathlib.Path(path).parts[-3])
    for name,lo,hi,mark in [
        ('C1',0x01c74000,0x01c75100,0x43314d4b),
        ('C0 IRQ',0x01c7a100,0x01c7c000,0x49525153)
    ]:
        l,h=lo-0x01c00000,hi-0x01c00000
        assert len(b)>=h
        seq=list(struct.unpack('<'+str((h-l)//4)+'I',b[l:h]))
        prefix=next((i*4 for i,x in enumerate(seq) if x!=mark),h-l)
        print(name,'marked low bytes',prefix,'used upper bytes',h-l-prefix)
