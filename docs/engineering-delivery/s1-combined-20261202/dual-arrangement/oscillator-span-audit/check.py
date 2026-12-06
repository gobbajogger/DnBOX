import random,unittest
from census import span_ok,quiet
M=(1<<32)-1

class ExactGeometry(unittest.TestCase):
 def test_safe_away_from_every_edge(self):
  self.assertTrue(span_ok(0x40000000,0x04000000,1,True,7))

 def test_endpoints_can_both_be_quiet_while_interior_crosses_edge(self):
  p,s,n=0x40000000,0x08000000,15
  self.assertTrue(quiet(p,s,1,True))
  self.assertTrue(quiet((p+s*(n-1))&M,s,1,True))
  self.assertFalse(span_ok(p,s,1,True,n))

 def test_random_admission_is_exact_against_per_sample_guard(self):
  r=random.Random(909)
  for _ in range(50000):
   k=r.choice((0,1,2)); shift=r.choice((False,True))
   s=r.choice((0,1,1024,1<<28,r.randrange(1<<28)))
   n=r.randint(1,15)
   edge=r.choice((0,0x20000000,0x80000000,r.getrandbits(32)))
   p=(edge+r.randint(-16,16)*s+r.randint(-1026,1026))&M
   exact=all(quiet((p+i*s)&M,s,k,shift) for i in range(n))
   self.assertFalse(span_ok(p,s,k,shift,n) and not exact,(p,s,k,shift,n))

if __name__=='__main__':unittest.main()
