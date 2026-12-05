import unittest
from domains import in_copy

class CopyDomains(unittest.TestCase):
    def test_exact_edges(self):
        b=(0x100,0x180,0x220)
        items=[
          ([0xfe,0x100],[0,0]),([0x100,0x102],[1,0]),
          ([0x17e,0x180],[1,0]),([0x180,0x182],[0,1]),
          ([0x21e,0x220],[0,1]),([0x220,0x222],[0,0]),
        ]
        for (a,z),want in items:
            self.assertEqual([in_copy(a,z,i,b) for i in (0,1)],want)
    def test_bodies_may_not_straddle(self):
        for a,z in ((0xfe,0x102),(0x17e,0x182),(0x21e,0x222)):
            with self.assertRaises(AssertionError):
                in_copy(a,z,0,(0x100,0x180,0x220))
if __name__=='__main__': unittest.main()
