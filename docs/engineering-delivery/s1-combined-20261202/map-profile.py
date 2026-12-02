import os,sys,subprocess
from pathlib import Path
from bisect import bisect_right
from collections import defaultdict, Counter
elf,profile=sys.argv[1:]
lines=subprocess.check_output([os.environ.get('DNBOX_NM','nm'),'-nS',elf],text=True,stderr=subprocess.DEVNULL).splitlines()
sym={}; f=[]
for line in lines:
 q=line.split()
 if len(q) not in (3,4):continue
 try:a=int(q[0],16);k=q[-2];n=int(q[1],16) if len(q)==4 else 0
 except ValueError:continue
 sym[q[-1]]=a
 if n and k.lower() in ('t','w'):f.append((a,a+n,q[-1]))
f.sort(); starts=[u[0] for u in f]; bins=defaultdict(Counter)
for line in Path(profile).read_text().splitlines():
 core,pc,num=line.split();pc=int(pc,16);num=int(num)
 if sym['_s1_hot_start']<=pc<sym['_delay_lease_exec_end']:
  pc+=sym['_s1_hot_load']-sym['_s1_hot_start']
 i=bisect_right(starts,pc)-1
 key=f[i][2] if i>=0 and pc<f[i][1] else f'{pc&0xffffff00:#x}'
 bins[core][key]+=num
for core in ('0','1'):
 total=sum(bins[core].values())
 for k,n in bins[core].most_common(25): print(core,k,f'{100*n/total:.2f}%',n)
