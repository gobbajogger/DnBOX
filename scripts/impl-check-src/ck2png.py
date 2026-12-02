# ck2png.py SRC_DIR DST_DIR : *.rgb565be (240 wide, big-endian RGB565) -> PNG, 240x138 canvas, rows past the data black,
# channels scaled v*255//31 (r, b) and v*255//63 (g), floored. Matches the recap6 ck/png files.
import sys,os,glob
from PIL import Image
src,dst=sys.argv[1],sys.argv[2]; os.makedirs(dst,exist_ok=True)
for f in sorted(glob.glob(os.path.join(src,'*.rgb565be'))):
    d=open(f,'rb').read(); W,H=240,138; px=[]
    for i in range(0,W*H*2,2):
        if i+1<len(d): v=(d[i]<<8)|d[i+1]; px.append((((v>>11)&31)*255//31,((v>>5)&63)*255//63,(v&31)*255//31))
        else: px.append((0,0,0))
    im=Image.new('RGB',(W,H)); im.putdata(px); im.save(os.path.join(dst,os.path.basename(f)[:-9]+'.png'))
print('converted',len(glob.glob(os.path.join(src,'*.rgb565be'))))
