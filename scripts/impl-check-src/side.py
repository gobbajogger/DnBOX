import sys
from PIL import Image
# side.py out scale file1 file2 ... [crop x0,y0,x1,y1 via env CROP]
import os
out=sys.argv[1]; s=int(sys.argv[2]); fs=sys.argv[3:]
crop=os.environ.get("CROP")
ims=[Image.open(f).convert("RGB") for f in fs]
if crop:
    c=tuple(int(v) for v in crop.split(","))
    ims=[i.crop(c) for i in ims]
ims=[i.resize((i.width*s,i.height*s),Image.NEAREST) for i in ims]
cols=int(os.environ.get("COLS",len(ims)))
rows=(len(ims)+cols-1)//cols
W=ims[0].width;H=ims[0].height
o=Image.new("RGB",(cols*(W+6),rows*(H+6)),(255,0,255))
for k,i in enumerate(ims): o.paste(i,((k%cols)*(W+6),(k//cols)*(H+6)))
o.save(out)
