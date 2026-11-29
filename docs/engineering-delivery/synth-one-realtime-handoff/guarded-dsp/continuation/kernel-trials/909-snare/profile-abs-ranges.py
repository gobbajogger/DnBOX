from collections import Counter
from pathlib import Path
from struct import unpack_from
import sys,subprocess
elf,prof,ram=sys.argv[1:]
A={}
for l in subprocess.check_output(['nm','-nS',elf],text=True).splitlines():
 p=l.split()
 if len(p) in (3,4):A[p[-1]]=int(p[0],16)
ranges=[(0x2002d82,0x2003166,'kick'),(0x2003166,0x200349c,'snare shell'),(0x20629f4,0x2062bd0,'snare noise'),(0x200349c,0x2003bc0,'toms d9_render (incl old steady)'),(0x2003bc0,0x2003f6c,'rim'),(0x2003fc0,0x2004486,'sampled cymbals')]
delta=unpack_from('<i',Path(ram).read_bytes(),A['s1_hot_delta']-0x1c00000)[0]
start=A['_s1_hot_start'];stop=start+A['_s1_hot_load_end']-A['_s1_hot_load']
C=Counter()
for x in open(prof):
 c,a,n=x.split();n=int(n);a=int(a,16)
 if c!='1':continue
 if start<=a<stop:a-=delta
 C['all']+=n
 for lo,hi,k in ranges:
  if lo<=a<hi:C[k]+=n
print(C)
