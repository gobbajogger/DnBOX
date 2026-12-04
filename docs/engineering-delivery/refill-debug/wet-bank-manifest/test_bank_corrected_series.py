import unittest
from pathlib import Path
from runpy import run_path
sel=run_path('score-bank-pro.py')['select_artifacts']
from bank_shard import capture_key
class SeriesIsolation(unittest.TestCase):
    def test_corrected_board_capture_is_not_a_legacy_capture(self):
        old=sel(17,346,'elite',None)
        new=sel(17,346,'elite',None,'corrected')
        self.assertEqual(old[1:],new[1:])
        self.assertNotEqual(old[0],new[0])
        self.assertEqual(new[0].name,'bank-strict-peer-screen-elite-17-346')
        self.assertEqual(capture_key('corrected','elite',17,346), 'strict-peer-screen-elite-17-346')
    def test_wrong_series_or_mixed_diagnostic_arm_rejected(self):
        with self.assertRaises(ValueError): sel(17,346,'elite',None,'unknown')
        with self.assertRaises(ValueError): sel(303,649,'pro','candidate','corrected')
        with self.assertRaises(ValueError): capture_key('unknown','elite',17,346)
