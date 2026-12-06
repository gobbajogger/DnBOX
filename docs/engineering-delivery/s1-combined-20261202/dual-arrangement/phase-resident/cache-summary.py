import bisect, collections, pathlib, sys
base=pathlib.Path(sys.argv[1])
for mode in ('samplegroup','phasermac'):
    path=base/'passive'/f'{mode}-pro-p867-900-directpair'/'run.log'
    symbols=sorted((int(a,16),int(b,16),c,d) for line in (base/f'{mode}.syms').read_text().splitlines() if len(z:=line.split())==4 for a,b,c,d in (z,) if int(b,16)>0)
    counts=collections.Counter()
    totals=collections.Counter()
    addrs=[row[0] for row in symbols]
    unk=0
    for line in path.read_text().splitlines():
        if not line.startswith('dnbox-cache-miss,'): continue
        _,core,x,num=line.split(',')
        addr=int(x,16)
        num=int(num)
        i=bisect.bisect_right(addrs,addr)-1
        nearby=symbols[max(0,i-6):i+9]
        hits=[(min(a+b,addr+64)-max(a,addr),c,d) for a,b,c,d in nearby if a<addr+64 and a+b>addr]
        n=sorted(hits,key=lambda x:(-x[0],x[2]))[0][1:] if hits else ('?',hex(addr&~4095))
        counts[(int(core),*n)]+=num
        totals[int(core)]+=num
    print(mode,dict(sorted(totals.items())))
    for (c,kind,name),n in counts.most_common(35):print(c,kind,name,n,round(n*1e3/1.2e6,3))
