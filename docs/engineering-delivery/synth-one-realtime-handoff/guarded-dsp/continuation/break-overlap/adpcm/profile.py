from collections import Counter
from pathlib import Path
from struct import unpack_from
import sys,subprocess
elf,prof,ram=sys.argv[1:]
A={}
for l in subprocess.check_output(['nm','-nS',elf],text=True).splitlines():
 p=l.split()
 if len(p) in (3,4):A[p[-1]]=int(p[0],16)
ranges=[(0x2003c74,0x2004118,"909 sampled cymbals"),(0x2002baa,0x2004118,"d9_render")]
delta=unpack_from('<i',Path(ram).read_bytes(),A['s1_hot_delta']-0x1c00000)[0]
start=A['_s1_hot_start'];stop=start+A['_s1_hot_load_end']-A['_s1_hot_load']
C=Counter()
for x in open(prof):
 c,a,n=x.split();n=int(n);a=int(a,16)
 if c not in ("1","m1"):continue
 if start<=a<stop:a-=delta
 C[c+" all"]+=n
 for lo,hi,k in ranges:
  if lo<=a<hi:C[c+" "+k]+=n
print(C)
