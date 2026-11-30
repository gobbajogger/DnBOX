import unittest

from replay_clock import validate_clock


class ReplayClockTests(unittest.TestCase):
    def setUp(self):
        self.records = [
            {"event": "dma_witness", "hz": 5_760_000_000, "cycle_ticks": 16},
            {"event": "dma_epoch", "reason": "arm", "enabled": True, "tick": 75_000_000},
            {"event": "dma_edge", "seq": 1, "scheduled_tick": 141_846_720,
             "observed_tick": 141_846_720},
            {"event": "dma_edge", "seq": 2, "scheduled_tick": 208_693_440,
             "observed_tick": 208_693_456},
            {"event": "dma_edge", "seq": 3, "scheduled_tick": 275_540_160,
             "observed_tick": 275_540_176},
            {"event": "dma_end", "tick": 288_000_016, "next_scheduled_tick": 342_386_880},
        ]

    def validate(self):
        return validate_clock(self.records, duration_ms=50, coverage_start_ms=30)

    def test_scores_complete_stock_cadence(self):
        report = self.validate()
        self.assertEqual(report["first_edge_tick"], 141_846_720)
        self.assertEqual(report["dma_period_ticks"], 66_846_720)
        self.assertEqual(report["shot_overshoot_ticks"], 16)

    def test_rejects_changed_clock(self):
        self.records[0]["hz"] += 1
        with self.assertRaisesRegex(ValueError, "clock"):
            self.validate()

    def test_scores_public_emulator_clock_at_the_same_dma_rate(self):
        self.records[0].update(hz=2_880_000_000, cycle_ticks=8)
        for record in self.records[1:]:
            for field in ("tick", "scheduled_tick", "observed_tick", "next_scheduled_tick"):
                if field in record:
                    record[field] //= 2
        report = self.validate()
        self.assertEqual(report["first_edge_tick"], 70_923_360)
        self.assertEqual(report["dma_period_ticks"], 33_423_360)
        self.assertEqual(report["shot_overshoot_ticks"], 8)

    def test_rejects_relaxed_period_even_when_timestamps_increase(self):
        for index, delta in enumerate((0, 1000, 2000), start=2):
            self.records[index]["scheduled_tick"] += delta
            self.records[index]["observed_tick"] += delta
        self.records[-1]["next_scheduled_tick"] += 3000
        with self.assertRaisesRegex(ValueError, "period"):
            self.validate()

    def test_rejects_bad_footer_deadline(self):
        self.records[-1]["next_scheduled_tick"] += 16
        with self.assertRaisesRegex(ValueError, "deadline"):
            self.validate()

    def test_rejects_early_end_even_before_valid_next_edge(self):
        self.records[-1]["tick"] = 287_999_984
        with self.assertRaisesRegex(ValueError, "shot duration"):
            self.validate()

    def test_rejects_tail_after_requested_shot(self):
        self.records[-1]["tick"] = 294_000_000
        with self.assertRaisesRegex(ValueError, "shot duration"):
            self.validate()

    def test_rejects_missing_requested_head(self):
        with self.assertRaisesRegex(ValueError, "coverage start"):
            validate_clock(self.records, duration_ms=50, coverage_start_ms=24)

    def test_rejects_wrong_first_edge_after_arm(self):
        self.records[1]["tick"] -= 16
        with self.assertRaisesRegex(ValueError, "period"):
            self.validate()

    def test_rejects_edge_observed_a_period_behind(self):
        self.records[3]["observed_tick"] = self.records[4]["scheduled_tick"]
        with self.assertRaisesRegex(ValueError, "observed"):
            self.validate()

    def test_rejects_missing_final_edge_with_a_contiguous_earlier_prefix(self):
        self.records.pop(-2)
        self.records[-1]["next_scheduled_tick"] = 275_540_160
        with self.assertRaisesRegex(ValueError, "coverage end"):
            self.validate()
