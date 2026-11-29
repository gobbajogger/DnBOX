from pathlib import Path
d=Path(__file__).parent
old=(d/'engine-control.c').read_text()
new=(d/'fw/firmware/src/app/engine.c').read_text()
def func(s,name):
 a=s.index('static void '+name+'(')
 st=s.index('{',a); depth=1
 for i,c in enumerate(s[st+1:],st+1):
  if c=='{': depth+=1
  if c=='}':
   depth-=1
   if not depth:return s[a:i+1]
 raise Exception(name)
inc=[]
for n in ('meter','add_glide','scale_glide','kit_sends'):
 inc.append(func(old,n))
for n in ('mix_808_settled','mix_909_settled'):
 inc.append(func(new,n))
(d/'kit-under-test.h').write_text('\n'.join(inc))
