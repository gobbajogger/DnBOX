import unittest
from s1_scope_report import score


class S1ScopeReportTest(unittest.TestCase):
    fixture="pc 12 1 00000010 0 0 0 0\nspan 1 00000010 12 15 16 5 1 0"
    manifest={"start_tick":10,"end_tick":20,"peer_service_ticks":50,"watch":{"10":"voice","20":"room"}}

    def test_reports_cost_and_zero_calls_separately(self):
        r=score(self.fixture.splitlines(),self.manifest)
        self.assertEqual(r["unattributed_ticks"],34)
        self.assertEqual(r["scopes"]["voice"],{"calls":1,"service_ticks":16,"xip_ticks":5})
        self.assertEqual(r["zero_call_scopes"],["room"])

    def test_allows_zero_elapsed_slice_with_measured_service(self):
        r=score(self.fixture.replace("12 15 16","12 12 16").splitlines(),self.manifest)
        self.assertEqual(r["scopes"]["voice"]["service_ticks"],16)

    def test_refuses_unpaired_start_or_missing_capture(self):
        for s in ("",self.fixture.splitlines()[0],self.fixture.splitlines()[1]):
            with self.subTest(s=s), self.assertRaises(ValueError):
                score(s.splitlines(),self.manifest)

    def test_refuses_reversed_or_partial_spans(self):
        for end in (11,21):
            with self.subTest(end=end), self.assertRaisesRegex(ValueError,"partial"):
                score(self.fixture.replace("12 15 16",f"12 {end} 16").splitlines(),self.manifest)

    def test_refuses_overlap_and_excess(self):
        with self.assertRaisesRegex(ValueError,"overlap"):
            score((self.fixture+"\nspan-overlap 1 00000010 13").splitlines(),self.manifest)
        with self.assertRaisesRegex(ValueError,"budget"):
            score(self.fixture.splitlines(),dict(self.manifest,peer_service_ticks=10))
