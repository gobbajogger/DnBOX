import sys
from PIL import Image
# ink.py file y0 y1 [x0 x1]: print runs of columns differing from background (mode colour per column band)
f=sys.argv[1]; y0=int(sys.argv[2]); y1=int(sys.argv[3])
x0=int(sys.argv[4]) if len(sys.argv)>4 else 0; x1=int(sys.argv[5]) if len(sys.argv)>5 else 240
im=Image.open(f).convert("RGB"); px=im.load()
from collections import Counter
bg=Counter(px[x,y] for x in range(x0,x1) for y in range(y0,y1)).most_common(1)[0][0]
cols=[any(px[x,y]!=bg for y in range(y0,y1)) for x in range(x0,x1)]
runs=[];s=None
for i,c in enumerate(cols+[False]):
    if c and s is None: s=i
    if not c and s is not None: runs.append((s+x0,i-1+x0)); s=None
# merge runs with gap<=2 (letters)
m=[]
for r in runs:
    if m and r[0]-m[-1][1]<=3: m[-1]=(m[-1][0],r[1])
    else: m.append(r)
print(f.split('/')[-1], "bg",bg, m)
