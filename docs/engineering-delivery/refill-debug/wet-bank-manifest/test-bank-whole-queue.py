import json
from pathlib import Path
import unittest
from bank_whole_queue import validate, canonical_tape
class WholeBank(unittest.TestCase):
 def setUp(self): self.plan=json.loads(Path('fixture/stress.csv').read_text())
 def test_all_906_have_both_placements_on_both_boards(self):
  self.assertEqual(len(validate(self.plan)),1812)
 def test_removed_or_wrong_mirror_fail_closed(self):
  self.plan['rows'][1]['bass_a']=905
  with self.assertRaises(ValueError): validate(self.plan)
 def test_tape_matches_canonical_pro_proof(self):
  import hashlib
  expect=json.loads(Path('proof-bank-rebuilt-pro-17-346.json').read_text())['tape_hash']
  self.assertEqual(hashlib.sha256(canonical_tape(False)).hexdigest(),expect)
  self.assertNotEqual(canonical_tape(False),canonical_tape(True))
if __name__=='__main__':unittest.main()
