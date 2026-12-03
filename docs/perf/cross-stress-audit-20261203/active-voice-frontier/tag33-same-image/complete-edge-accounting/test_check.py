import unittest

from check import analyze

class Accounting(unittest.TestCase):
    def setUp(self):
        self.hard={
            "scores":{"fallback":{"dma":{"failed_edges":[2,8]}},"shortcut":{"dma":{"failed_edges":[2,4,5]}}},
            "new_failed":[4,5],"recovered":[8]}
        self.staged={"4":{"shortcut_bytes":2048},"5":{"shortcut_bytes":0}}
        w={"covered_bytes":2048,"retired_active_write":False,"trace_gap":False,"geometry_ok":True,"scheduled_tick":100}
        e={"logical":[512],"n":[256],"mask":[10],"hashes":[[0]*7],"emit":[12_000]}
        self.matched={"4":{"fallback_target":9,"shortcut_target":4,"fallback_witness":dict(w),"shortcut_witness":dict(w),
                            "fallback":{**e,"emit":[12_300]},"shortcut":dict(e)}}
        self.fallback={9:dict(w)}
        self.shortcut={4:dict(w)}

    def audit(self):
        return analyze(self.hard,self.staged,self.matched,self.fallback,self.shortcut)

    def test_earlier_failure_on_logical_match_and_stale_next_edge(self):
        r=self.audit()
        self.assertEqual(r["stale_follow_ons"],[5])
        self.assertEqual(r["matched_earlier_existing"][0]["output_lead_us"],300)

    def test_reject_false_native_receipt(self):
        self.fallback[9]["covered_bytes"]=4096
        with self.assertRaisesRegex(ValueError,"differs from native"):
            self.audit()

    def test_reject_different_work_at_same_number(self):
        self.matched["4"]["shortcut"]["logical"]=[513]
        with self.assertRaisesRegex(ValueError,"musical join"):
            self.audit()

    def test_fail_if_logical_callback_actually_slows(self):
        self.matched["4"]["shortcut"]["emit"]=[12_301]
        with self.assertRaisesRegex(ValueError,"non-improvement"):
            self.audit()
