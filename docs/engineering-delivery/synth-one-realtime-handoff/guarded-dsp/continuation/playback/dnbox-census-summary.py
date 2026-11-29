import sys, collections, bisect, subprocess
syms = []
def addr(name):
    return next(int(l.split()[0],16) for l in subprocess.check_output(['nm',sys.argv[1]],stderr=subprocess.DEVNULL,text=True).splitlines() if l.endswith(' '+name))
start, end, ram = map(addr,['_s1_hot_load','_s1_hot_load_end','_s1_hot_start'])
for line in subprocess.check_output(['nm','-nS',sys.argv[1]],stderr=subprocess.DEVNULL,text=True).splitlines():
    t=line.split()
    if len(t)==4 and t[2].lower()=='t':
        syms.append((int(t[0],16),int(t[1],16),t[3]))
keys=[s[0] for s in syms]
sum_ = [collections.Counter() for _ in range(2)]
by_ram = [collections.Counter() for _ in range(2)]
for l in open(sys.argv[2]):
    c, pc, cnt=l.split()
    c,pc,cnt=int(c),int(pc,16),int(cnt)
    was_ram=ram <= pc < ram+end-start
    if was_ram: pc += start-ram
    i=bisect.bisect_right(keys,pc)-1
    if i >= 0 and pc < syms[i][0]+syms[i][1]:
        name=syms[i][2]
    else:
        name='[unmapped]'
    sum_[c][name]+=cnt
    if was_ram:
        by_ram[c][name]+=cnt
for c,s in enumerate(sum_):
    print(c, 'total', sum(s.values()))
    for name, count in s.most_common(42):
        print(f'{100*count/sum(s.values()):6.2f} {count:11,} {by_ram[c][name]:11,} {name}')
