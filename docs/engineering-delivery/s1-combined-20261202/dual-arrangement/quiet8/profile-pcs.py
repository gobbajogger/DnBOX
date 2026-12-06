"""Attribute diagnostic CPU PC samples to native linked functions, including copied code."""
import os,sys,subprocess
from bisect import bisect_right
from collections import Counter
_,elf,path=sys.argv
sym={}
func=[]
for row in subprocess.check_output([os.environ['DNBOX_NM'],'-nS',elf],text=True).splitlines():
    p=row.split()
    if len(p) in (3,4):
        sym[p[-1]]=int(p[0],16)
        if len(p)==4 and p[-2] in 'tTwW' and int(p[1],16)>0:
            func.append((int(p[0],16),int(p[1],16),p[-1]))
starts=[f[0] for f in func]
ram=sym['_s1_hot_start']; load=sym['_s1_hot_load']; end=ram+sym['_delay_lease_load_end']-load
bins=[Counter(),Counter()]
for row in open(path):
    core,addr,count=row.split()
    if core not in ('0','1'): continue
    addr=int(addr,16)
    if ram<=addr<end: addr+=load-ram
    i=bisect_right(starts,addr)-1
    f=func[i] if i>=0 else (0,0,'')
    bins[int(core)][f[2] if addr<f[0]+f[1] else f'unmapped_{addr>>12:x}xxx']+=int(count)
for i,b in enumerate(bins):
    print('core',i,'samples',sum(b.values()))
    for name,count in b.most_common(24):
        print('%6.2f%% %8d %s'%(100*count/sum(b.values()),count,name))
