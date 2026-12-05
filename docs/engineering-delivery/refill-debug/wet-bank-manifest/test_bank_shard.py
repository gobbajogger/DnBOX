import copy
import json
import unittest
from pathlib import Path
from bank_shard import select, ensure_space
ROOT=Path(__file__).resolve().parent
FIXTURE=json.loads((ROOT/'fixture/stress.csv').read_text())
class PlannedQueue(unittest.TestCase):
    def test_third_shard_matches_verified_plan(self):
        rows=select(FIXTURE,3)
        self.assertEqual([(x['model'],x['bass_a'],x['bass_b']) for x in rows],
          [('pro',826,419),('pro',419,826),('elite',826,419),('elite',419,826),('pro',17,346),('pro',346,17)])
    def test_wrong_profile_cannot_satisfy_stress(self):
        d=copy.deepcopy(FIXTURE)
        d['rows'][12]['profile']='authored'
        with self.assertRaises(ValueError): select(d,3)
    def test_one_order_missing_is_not_a_complete_shard(self):
        d=copy.deepcopy(FIXTURE)
        del d['rows'][13]
        with self.assertRaises(ValueError): select(d,3)
    def test_changed_duration_is_not_routine_screen(self):
        d=copy.deepcopy(FIXTURE)
        d['rows'][12]['duration_ms']=180000
        with self.assertRaises(ValueError): select(d,3)
    def test_empty_shard_does_not_report_complete(self):
        with self.assertRaises(ValueError): select(FIXTURE,303)

    def test_protects_space_for_each_not_yet_started_capture(self):
        ensure_space((256+6*8) << 20,6)
        with self.assertRaisesRegex(RuntimeError,'space'):
            ensure_space(((256+6*8) << 20)-1,6)
