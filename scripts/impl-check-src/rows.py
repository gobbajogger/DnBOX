import sys
from PIL import Image
from collections import Counter
f=sys.argv[1]; x0,x1,y0,y1=map(int,sys.argv[2:6])
im=Image.open(f).convert("RGB"); px=im.load()
bg=Counter(px[x,y] for x in range(x0,x1) for y in range(y0,y1)).most_common(1)[0][0]
out=[]
for y in range(y0,y1):
    n=sum(px[x,y]!=bg for x in range(x0,x1)); out.append(f"{y}:{n}")
print(f.split('/')[-1],bg," ".join(out))
