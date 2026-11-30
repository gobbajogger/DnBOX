import sys,collections,subprocess,bisect
syms=[]
for line in subprocess.check_output(['nm','-nS',sys.argv[1]],stderr=subprocess.DEVNULL,text=True).splitlines():
    t=line.split()
    if len(t)==4: syms.append((int(t[0],16),int(t[1],16),t[3]))
keys=[s[0] for s in syms]
def name(addr):
    i=bisect.bisect_right(keys,addr)-1
    if i>=0 and addr<syms[i][0]+syms[i][1]:
        return syms[i][2]
    return '??'
per_line=[collections.Counter(),collections.Counter()]
per_target=[collections.Counter(),collections.Counter()]
for l in open(sys.argv[2]):
    c,pc,target,n=l.split()
    c,pc,target,n=int(c),int(pc,16),int(target,16),int(n)
    per_line[c][target]+=n
    per_target[c][name(target+32)]+=n
for c in range(2):
    print(c,'total',sum(per_line[c].values()))
    print(per_target[c].most_common(28))
    for a,n in per_line[c].most_common(28):
        print(f'{a:08x}', n, 'set', (a>>6)&127,name(a+32))
