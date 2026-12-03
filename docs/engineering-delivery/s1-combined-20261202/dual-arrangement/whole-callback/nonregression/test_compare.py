import unittest
from compare import compare_rows, compare_pcm
from pathlib import Path
import tempfile

def receipt(peak=10000,failed=0,guard=0,xrun=0):
    return dict(peak_us=peak,dma_failed_edge_count=failed,firmware_xruns=xrun,guard_activations=guard)
class CompareTest(unittest.TestCase):
    def test_faster_but_guard_or_edge_regressions(self):
        for row in (receipt(9000,guard=1),receipt(9000,failed=1),receipt(9000,xrun=1)):
            self.assertTrue(compare_rows(receipt(),row))
    def test_one_slow_row_is_regression(self):
        self.assertIn("peak_us",compare_rows(receipt(),receipt(10001)))
        self.assertFalse(compare_rows(receipt(10001),receipt()))
    def test_measured_pcm_prefix_and_full(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a",Path(d)/"b"
            a.write_bytes(b"x"*2048*4)
            b.write_bytes(b"x"*2048*3+b"y"*2048)
            self.assertEqual(compare_pcm(a,b,3),"equal")
            self.assertEqual(compare_pcm(a,b,4),"different")
            with self.assertRaises(ValueError):compare_pcm(a,b,5)
    def test_no_claim_without_healthy_prefix(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a",Path(d)/"b"
            a.write_bytes(b"x"*2048); b.write_bytes(a.read_bytes())
            self.assertEqual(compare_pcm(a,b,0),"unavailable")

class CohortTest(unittest.TestCase):
    def test_missing_either_board_is_not_partial_pass(self):
        from compare import evaluate
        cases=[dict(case="held",model=m) for m in ("elite","pro")]
        with self.assertRaisesRegex(ValueError,"missing or extra"):
            evaluate(cases,{},cases,cases[:1],None,None,cohort=("held",))

    def test_fast_row_does_not_cancel_regression_or_changed_event(self):
        from compare import evaluate
        from unittest.mock import patch
        cases=[dict(case="held",model=m) for m in ("elite","pro")]
        pins=dict(elf_by_side={s:{m:s+m for m in ("elite","pro")} for s in ("baseline","candidate")})
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"a"; f.write_bytes(b"x"*2048)
            def cooked(row,want,side,*_):
                k=(want["model"],side)
                t={("elite","baseline"):1000,("elite","candidate"):900,
                   ("pro","baseline"):1000,("pro","candidate"):1001}[k]
                event=[dict(sample=1 if k==("pro","candidate") else 0,kind="midi")]
                return dict(receipt=receipt(peak=t),values=[t],first_failure=None,
                    path={"pcm":f,"state":f},events=event,pcm_halves=1,arm_tick=0,
                    score={"failed_edges":[]},callback_faults={"guard_activations":[0],"firmware_xruns":[0]},
                    lay=dict(dma_bank_bytes=4096,dma_frames=512,audio_queue_bytes=0))
            with patch("compare.assess",side_effect=cooked):
                r=evaluate(cases,pins,cases,cases,None,None,cohort=("held",))
            self.assertFalse(r["no_observed_regression"])
            self.assertFalse(r["release_approval"])
            self.assertIn("events/presentation samples differ",r["rows"][1]["problems"])
            self.assertIn("individual callback slower",r["rows"][1]["problems"])

class EdgeRegressionTest(unittest.TestCase):
    def test_same_count_shift_rejected_and_reported(self):
        from compare import evaluate
        from unittest.mock import patch
        cases=[dict(case="held",model=m) for m in ("elite","pro")]
        pins=dict(elf_by_side={s:{m:s+m for m in ("elite","pro")} for s in ("baseline","candidate")})
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"a"; f.write_bytes(b"x"*2048*10)
            def cooked(row,want,side,*_):
                bad=[5,9] if want["model"]=="pro" and side=="candidate" else [5,8]
                return dict(receipt=receipt(peak=1000,failed=2),values=[1000]*8,first_failure=5,
                    score={"failed_edges":bad},path={"pcm":f,"state":f},events=[],pcm_halves=10,arm_tick=0,
                    callback_faults={"guard_activations":[0]*8,"firmware_xruns":[0]*8},
                    lay=dict(dma_bank_bytes=4096,dma_frames=512,audio_queue_bytes=0))
            with patch("compare.assess",side_effect=cooked):
                r=evaluate(cases,pins,cases,cases,None,None,cohort=("held",))
            self.assertFalse(r["no_observed_regression"])
            self.assertIn("newly failed DMA edge",r["rows"][1]["problems"])
            self.assertEqual([9],r["rows"][1]["newly_failed_dma_edges"])
            self.assertEqual([8],r["rows"][1]["recovered_dma_edges"])
