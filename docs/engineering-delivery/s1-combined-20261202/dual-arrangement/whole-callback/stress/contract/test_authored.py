from pathlib import Path
import json,unittest
from authored import DEFAULT,generate,validate_terminal,validate_progress

class Authored(unittest.TestCase):
    def test_actual_fixture_and_separate_explicit_clock(self):
        if not DEFAULT.is_file():self.skipTest("retained input not attached")
        a=generate("pro",DEFAULT,5,"existing-play-key")
        b=generate("pro",DEFAULT,5,"external-usb-candidate")
        self.assertEqual(a["programs"],[35,38]); self.assertEqual(len(a["midi"].split(";")),12)
        self.assertTrue(b["requires_external_source_fixture"]);self.assertEqual(b["keys"],"")
        clocks=[int(x.split(":")[0]) for x in b["midi"].split(";") if x.endswith(":f8")]
        self.assertEqual(len(clocks),995)
        self.assertTrue(all(y-x==20 for x,y in zip(clocks,clocks[1:])))
    def test_retained_native_snapshot_never_progress(self):
        p=Path("/tmp/dnperf/src/docs/engineering-delivery/s1-combined-20261202/dual-arrangement/whole-bank-cost/arp-load.jsonl")
        if not p.is_file():self.skipTest("historical retained native fixture unavailable")
        old=json.loads(p.read_text().splitlines()[0])
        r=validate_terminal(old)
        self.assertFalse(r["native_progress_verified"]);self.assertFalse(r["simultaneous_12_verified"])
        old["lanes"][1]["roots"]=[40,42,44,46,48,50]
        with self.assertRaisesRegex(ValueError,"cohort"):validate_terminal(old)
    def test_positive_progress_and_reject_missing_late_offs(self):
        base=dict(elf_sha256="e",log_sha256="l",provenance="logical-render-frame-only")
        def f(start):
            ev=[(0,start+i,40,88 if i%2==0 else 0,1 if i%2==0 else 2) for i in range(6)]
            return dict(base,first_frame=start,last_frame_exclusive=start+512,lane_a=ev,lane_b=ev)
        early, late=f(0),f(200000)
        self.assertTrue(validate_progress(early,late,"e")["native_progress_verified"])
        late["lane_b"]=late["lane_b"][:2]
        with self.assertRaisesRegex(ValueError,"progress"): validate_progress(early,late,"e")
