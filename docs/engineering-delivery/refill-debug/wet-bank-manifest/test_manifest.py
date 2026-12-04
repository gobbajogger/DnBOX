import unittest
from make_manifest import pairs, runs

class Coverage(unittest.TestCase):
    def test_disallows_exact_duplicate_payload_pair(self):
        order=[(1,'b'),(2,'c'),(3,'a'),(4,'a')]
        out=pairs(order)
        self.assertCountEqual([i for row in out for i in row],[1,2,3,4])
        self.assertTrue(all(dict(order)[a]!=dict(order)[b] for a,b in out))

    def test_keeps_expensive_compatible_pair_first(self):
        self.assertEqual(pairs([(6,'a'),(5,'a'),(4,'b'),(3,'c')])[0],(6,4))

    def test_rejects_unmatchable_inventory(self):
        with self.assertRaises(ValueError):pairs([(0,'a'),(1,'b'),(2,'a'),(3,'a')])

    def test_each_lane_and_board_exactly_once(self):
        result=runs([(1,8),(5,2)])
        self.assertEqual(len(result),8)
        for model in ('pro','elite'):
            self.assertCountEqual([r['bass_a'] for r in result if r['model']==model],[1,8,5,2])
            self.assertCountEqual([r['bass_b'] for r in result if r['model']==model],[1,8,5,2])
        self.assertTrue(all(r['status']=='not_run' for r in result))
        self.assertEqual([r['shard'] for r in result],[1,1,1,1,1,1,1,2])
