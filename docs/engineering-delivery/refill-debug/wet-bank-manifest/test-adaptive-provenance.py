import copy,json,unittest
from pathlib import Path
from adaptive_provenance import qualify
class Provenance(unittest.TestCase):
 def setUp(self): self.raw=json.loads(Path('pair4-route-counterfactual.json').read_text())
 def test_capture_is_bound_to_exact_order_and_no_deadline_recovery(self):
  r=qualify(self.raw,'pair4')
  self.assertEqual(r['legal_job_mask'],14)
  self.assertEqual(r['masks'],[10,6])
  self.assertEqual(r['current']['dma_miss'],True)
  self.assertEqual(r['alternate']['dma_miss'],True)
 def test_wrong_work_or_injected_second_span_is_rejected(self):
  for key,val in (('end_lane_signatures_equal',False),('changed_span',1),('firmware_sha256','bad')):
   r=copy.deepcopy(self.raw);r[key]=val
   with self.assertRaises(ValueError):qualify(r,'pair4')
 def test_no_half_ready_can_be_scored_as_success(self):
  self.raw['reroute']['failed_at_edge_363']=False
  with self.assertRaises(ValueError):qualify(self.raw,'pair4')
if __name__=='__main__':unittest.main()
