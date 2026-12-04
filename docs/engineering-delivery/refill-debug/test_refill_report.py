"""Contracts for the offline debug bench, independent of the emulator or device."""
from copy import deepcopy
import unittest

try:
    from refill_report import compare
except ImportError:
    compare = lambda *_: {"implemented": False}


def sample(coverage=4096, active_write=False, stage4_ns=-689800,
           callback=164, tick=218):
    return {
        "pair_key": "Pro:#867/#900:sealed-example",
        "logical_callback": callback,
        "event_anchor": "held-chord:accepted-event-anchor",
        "physical_edge": tick,
        "coverage_at_flip_bytes": coverage,
        "active_bank_write": active_write,
        "capture_complete": True,
        "guard": True,
        "stages_ns_from_flip": {"mix_complete": stage4_ns},
    }


class RefillReportTest(unittest.TestCase):
    def test_partial_then_overwritten_is_not_an_inferred_cpu_cause(self):
        before = sample()
        after = sample(2048, True, -514400)
        result = compare(before, after)
        self.assertEqual(result.get("observation"), "incomplete_then_active_write")
        self.assertEqual(result.get("candidate_missing_bytes"), 2048)
        self.assertEqual(result.get("stage_delta_ns"), {"mix_complete": 175400})
        self.assertEqual(result.get("cause"), "not established")

    def test_physical_edge_can_shift_without_relabeling_logical_callback(self):
        result = compare(sample(), sample(tick=219))
        self.assertEqual(result.get("physical_edges"), [218, 219])
        self.assertEqual(result.get("observation"), "complete_no_active_write")

    def test_mismatched_music_cannot_be_compared(self):
        different = deepcopy(sample())
        different["event_anchor"] = "unmatched"
        with self.assertRaisesRegex(ValueError, "event_anchor"):
            compare(sample(), different)

    def test_missing_observer_evidence_cannot_pass(self):
        after = sample()
        after["capture_complete"] = False
        result = compare(sample(), after)
        self.assertEqual(result.get("observation"), "insufficient_evidence")
        self.assertIsNone(result.get("candidate_missing_bytes"))

    def test_guard_is_not_a_release_pass(self):
        result = compare(sample(), sample())
        self.assertEqual(result.get("guard"), {"control": True, "candidate": True})
        self.assertNotIn("release_pass", result)

    def test_capture_missing_stage_reports_coverage_gap(self):
        after = sample()
        after["stages_ns_from_flip"] = {}
        result = compare(sample(), after)
        self.assertEqual(result.get("unpaired_stages"), ["mix_complete"])
        self.assertEqual(result.get("stage_delta_ns"), {})

    def test_active_write_fails_even_if_bank_was_complete(self):
        result = compare(sample(), sample(active_write=True))
        self.assertEqual(result.get("observation"), "active_bank_write")

    def test_full_coverage_does_not_erase_late_refill(self):
        late = sample()
        late["late_refill"] = True
        r = compare(sample(), late)
        self.assertEqual(r.get("observation"), "late_refill")
        self.assertEqual(r.get("candidate_missing_bytes"), 0)

    def test_out_of_range_coverage_is_invalid(self):
        with self.assertRaisesRegex(ValueError, "coverage"):
            compare(sample(), sample(4097))


if __name__ == "__main__":
    unittest.main()
