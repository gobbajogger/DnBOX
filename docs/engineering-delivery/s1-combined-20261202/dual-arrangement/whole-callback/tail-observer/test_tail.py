import unittest
from tail_analyze import StoreGroup, close_callback


class Split(unittest.TestCase):
    def test_phase_owned_after_flip(self):
        g=StoreGroup(0,1,20,21,1024,10,4500,4502,900,4400)
        self.assertEqual(close_callback([g],bank=0,edge=21,deadline=4450)["last_active"],4502)

    def test_other_bank_never_counts(self):
        a=StoreGroup(1,1,20,21,1024,10,4500,4502,900,4400)
        with self.assertRaises(ValueError):
            close_callback([a],bank=0,edge=21,deadline=4450)

    def test_predeadline_active_flag_rejected(self):
        g=StoreGroup(0,1,20,21,1024,10,4300,4302,900,4400)
        with self.assertRaises(ValueError):
            close_callback([g],bank=0,edge=21,deadline=4450)

    def test_overlapping_core_intervals_are_not_summed(self):
        g=StoreGroup(0,1,20,21,1024,10,4500,4502,900,4400)
        out=close_callback([g],bank=0,edge=21,deadline=4450,spans=[
              ("FX",1,(4000,4010),(4300,4310)),
              ("master",0,(4100,4100),(4350,4350))])
        self.assertEqual(out["parallel_tail_ticks"],(290,310))

    def test_ambiguous_active_flip_rejected(self):
        g=StoreGroup(0,1,20,22,1024,10,4500,4502,900,4400)
        with self.assertRaises(ValueError):
            close_callback([g],bank=0,edge=21,deadline=4450)
