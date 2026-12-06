import unittest
from contract import validate_result, tape

class ContractTest(unittest.TestCase):
    def setUp(self):
        self.witness=dict(dma_scored_halves=2005,dma_refill_verified=True,
            dma_failed_edge_count=0,witness_clock_hz=2880000000,witness_end_tick=69120000000)
        self.metrics=dict(peak_us=10809, firmware_xruns=0,guard_activations=0)
    def test_clean_held_is_not_release_or_service(self):
        r=validate_result(self.witness,self.metrics,24000)
        self.assertTrue(r["held_timing_pass"])
        self.assertEqual(r["coverage"]["release_retrigger"],"not-exercised")
        self.assertEqual(r["coverage"]["controlled_ui_usb_pressure"],"not-exercised")
        self.assertFalse(r["release_certified"])
    def test_failing_valid_score_not_missing(self):
        r=validate_result(dict(self.witness,dma_refill_verified=False,dma_failed_edge_count=1),self.metrics,24000)
        self.assertFalse(r["held_timing_pass"])
    def test_bad_time_or_arbitrary_no_work_flags(self):
        for w in (dict(self.witness,dma_scored_halves=669),
                  dict(self.witness,dma_refill_verified=True,dma_failed_edge_count=1),
                  dict(self.witness,witness_end_tick=69000000000)):
            with self.assertRaises(ValueError): validate_result(w,self.metrics,24000)
    def test_exact_both_ingress_held_only(self):
        t=tape(5)
        self.assertEqual(t["keys"],"3555:SEQ PLAY,3605:SEQ PLAY^")
        self.assertEqual(t["midi"].split(";")[:2],["4405:913058","4405:923058"])
        self.assertEqual(len(t["midi"].split(";")),12)
        self.assertNotIn(":81",t["midi"])
