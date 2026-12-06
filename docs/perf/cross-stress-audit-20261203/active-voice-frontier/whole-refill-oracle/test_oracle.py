import unittest
from oracle import constrain,dry_bound,ordered_terms

class Oracle(unittest.TestCase):
    def test_overlap_not_granted_as_room(self):
        self.assertEqual(dry_bound((10,15),(18,25),[(8,15,14,26)]),(15,0))
    def test_subtract_union_once_not_optimistic_room(self):
        self.assertEqual(dry_bound((10,15),(40,50),[(16,18,32,35),(20,24,37,39)]),(21,19))
    def test_same_core_order_and_uncertain_other_core(self):
        es=[dict(core=1,lo=10,hi=20),dict(core=0,lo=12,hi=12),dict(core=1,lo=8,hi=15)]
        constrain(es)
        self.assertEqual([(e['lo'],e['hi'])for e in es],[(10,15),(12,12),(10,15)])
        with self.assertRaises(ValueError):constrain([dict(core=1,lo=15,hi=20),dict(core=1,lo=9,hi=14)])
    def test_float_terms_cannot_reduce_independently(self):
        terms=[16777216.,0.,-16777216.,0.5]
        ref=ordered_terms(terms)
        self.assertEqual(ref,0.5)
        self.assertNotEqual(ordered_terms([ordered_terms(terms[:2]),ordered_terms(terms[2:])]),ref)
if __name__=='__main__':unittest.main()
