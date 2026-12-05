"""Contract tests using constructed rows in the legacy capture formats."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

try:
    from trace_receipt import capture
except ImportError:
    capture = lambda *_: {}


class CaptureTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.arm = 100
        self.period = 33423360
        self.flip = self.arm + self.period * 2
        self.next = self.flip + self.period
        self.job_start = self.flip - 1500000
        self.rows = [
            {"hz": 2880000000},
            {"event": "dma_epoch", "reason": "arm", "epoch": 4, "tick": self.arm},
            {"event": "dma_edge", "epoch": 4, "seq": 1, "scheduled_tick": self.flip-self.period,
             "active_half": 1, "retired_half": 0, "covered_bytes": 4096,
             "geometry_ok": True, "trace_gap": False, "retired_active_write": False, "priming": True},
            {"event": "dma_edge", "epoch": 4, "seq": 2, "scheduled_tick": self.flip,
             "active_half": 0, "retired_half": 1, "covered_bytes": 2048,
             "geometry_ok": True, "trace_gap": False, "retired_active_write": False, "priming": False},
            {"event": "dma_edge", "epoch": 4, "seq": 3, "scheduled_tick": self.next,
             "active_half": 1, "retired_half": 0, "covered_bytes": 4096,
             "geometry_ok": True, "trace_gap": False, "retired_active_write": True, "priming": False},
            {"event": "dma_footer", "edges": 3, "tick": self.next+100, "next_scheduled_tick": self.next+self.period},
        ]
        self.stage = (
            f"{self.job_start} 1c3b8f8 4 00000100\n"
            + "".join(f"{self.job_start + (i+1)*1000} 1c3b500 1 {i:02x}\n" for i in range(5))
            + f"{self.flip+500} 1c3b8f8 4 00000080\n"
        )
        (self.d / "symbols").write_text("01c3b8f8 b eng_job_arg\n01c3b500 b eng_stage\n")
        self.manifest = {"pair_key":"fixture", "logical_callback":164, "event_anchor":"accepted-anchor",
                         "physical_edge":2, "job_start_tick":self.job_start, "job_arg":256,
                         "guard_at_callback":True}
        self.write()

    def write(self):
        for row in self.rows:
            if row.get("event") == "dma_edge":
                row.setdefault("observed_tick", row["scheduled_tick"])
                row.setdefault("last_write_tick", row["scheduled_tick"] - 100)
                row.setdefault("active_fingerprint", "aaaa")
                row.setdefault("retired_fingerprint", "aaaa")
        raw = "".join(json.dumps(row) + "\n" for row in self.rows).encode()
        route = self.stage.encode()
        (self.d / "dma.jsonl").write_bytes(raw)
        (self.d / "route.trace").write_bytes(route)
        (self.d / "score.json").write_text(json.dumps({
            "arm_tick": self.arm,
            "raw_dma_sha256": hashlib.sha256(raw).hexdigest(),
            "trace_sha256": hashlib.sha256(route).hexdigest(),
        }))

    def test_coverage_uses_activating_flip_but_active_write_uses_retirement(self):
        r = capture(self.d, self.d / "score.json", self.manifest)
        self.assertEqual(r.get("coverage_at_flip_bytes"), 2048)
        self.assertIs(r.get("active_bank_write"), True)
        self.assertEqual(r.get("stages_ns_from_flip", {}).get("mix_complete"), -519097)

    def test_missing_retirement_cannot_score_active_writes(self):
        self.rows.pop(-2)
        self.write()
        with self.assertRaisesRegex(ValueError, "retirement"):
            capture(self.d, self.d / "score.json", self.manifest)

    def test_digest_mismatch_refuses_raw_capture(self):
        with (self.d / "dma.jsonl").open("a") as f:
            f.write("\n")
        with self.assertRaisesRegex(ValueError, "digest"):
            capture(self.d, self.d / "score.json", self.manifest)

    def test_ambiguous_mapping_is_not_guessed(self):
        self.manifest["job_start_tick"] += 1
        with self.assertRaisesRegex(ValueError, "job"):
            capture(self.d, self.d / "score.json", self.manifest)

    def test_timing_instrumentation_is_not_a_cpu_cause(self):
        r = capture(self.d, self.d / "score.json", self.manifest)
        self.assertNotIn("cause", r)
        self.assertNotIn("cpu_busy", r)

    def test_fingerprint_change_detects_unflagged_active_modification(self):
        self.rows[-2]["retired_fingerprint"] = "bbbb"
        self.rows[-2]["retired_active_write"] = False
        self.write()
        r = capture(self.d, self.d / "score.json", self.manifest)
        self.assertIs(r["active_bank_write"], False)
        self.assertIs(r["active_bank_modified"], True)

    def test_full_coverage_after_scheduled_flip_is_late(self):
        e = self.rows[-3]
        e.update(covered_bytes=4096, last_write_tick=self.flip+5, observed_tick=self.flip+10)
        self.rows[-2]["retired_active_write"] = False
        self.write()
        r = capture(self.d, self.d / "score.json", self.manifest)
        self.assertIs(r.get("late_refill"), True)

    def test_gap_cannot_be_marked_complete(self):
        self.rows[-2]["trace_gap"] = True
        self.write()
        with self.assertRaisesRegex(ValueError, "gap"):
            capture(self.d, self.d / "score.json", self.manifest)

if __name__ == "__main__":
    unittest.main()
