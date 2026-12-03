import random
M=(1<<32)-1
def stock(tag,p,step,f):
 r=step+1024
 if step>2**28: return False
 edges={3:[0,2**31]+([2**29] if f else []),5:[0,2**29],7:[0,2**31]}[tag]
 return all((p+r-e)&M>2*r for e in edges)
from ctypes import CDLL, c_uint32, c_int
admits = CDLL("./span.so").admits
admits.argtypes = [c_int,c_uint32,c_uint32,c_uint32,c_int]
# Two individually quiet endpoints conceal a BLEP hit at 1/2.
assert not admits(3,0x74000000,0x06000000,5,True), 'quiet endpoints crossed edge'
assert admits(7,0x20000000,0x01000000,8,True)
assert admits(5,0x90000000,0x01000000,8,True)
assert admits(3,0x30000000,0x01000000,8,True)
rng=random.Random(0x656627)
cnt={}
for tag in (3,5,7):
 for n in range(1,9):
  for i in range(10000):
   p=rng.getrandbits(32); s=rng.randrange(2**28+2); f=bool(i%2)
   if admits(tag,p,s,n,f):
    assert all(stock(tag,(p+j*s)&M,s,f) for j in range(n)),(tag,p,s,n,f)
    cnt[tag]=cnt.get(tag,0)+1
print(cnt)
