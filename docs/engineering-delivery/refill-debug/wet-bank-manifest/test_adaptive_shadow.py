"""Contract tests for the standalone, non-controlling route model."""
import unittest
from dataclasses import replace

try:
    import adaptive_shadow as shadow
except ModuleNotFoundError as e:
    if e.name != "adaptive_shadow":
        raise
    shadow = None

KEY = "pro|A419-B826|span2-256|pre-guard"


class AdaptiveShadowTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(shadow, "the offline route model is not implemented")

    def observation(self, i, stock=11000, alt=10200, **kw):
        return shadow.PairedObservation(
            f"independent-run-{i}",
            shadow.RouteSample(KEY, 10, stock, False, kw.pop("stock_miss", False)),
            shadow.RouteSample(KEY, 6, alt, False, kw.pop("alt_miss", False)),
            **{"comparable": True, **kw},
        )

    def decision(self, observations=(), **kw):
        return shadow.recommend(**{
            "state_key": KEY, "allowed_mask": 15, "stock_mask": 10,
            "alternative_mask": 6, "guard_active": False,
            "observations": observations, **kw,
        })

    def observations(self, **kw):
        return [self.observation(i, **kw) for i in range(3)]

    def test_selects_an_alternative_only_with_repeated_safe_callback_savings(self):
        d = self.decision([
            self.observation(0, 11000, 10200, stock_miss=True),
            self.observation(1, 11020, 10230, stock_miss=True),
            self.observation(2, 11040, 10210, stock_miss=True),
        ])
        self.assertEqual((d.mask, d.reason, d.pairs), (6, "shadow_alternative", 3))
        self.assertEqual((d.min_gain_us, d.alternative_headroom_us), (790, 579))

    def test_no_training_keeps_stock(self):
        d = self.decision()
        self.assertEqual((d.mask, d.reason, d.pairs), (10, "insufficient_pairs", 0))

    def test_repeated_receipt_is_not_independent_evidence(self):
        d = self.decision([self.observation(0)] * 3)
        self.assertEqual((d.mask, d.reason, d.pairs), (10, "insufficient_pairs", 1))

    def test_conflicting_receipts_are_incomparable(self):
        d = self.decision([self.observation(0), self.observation(0, alt=10201)])
        self.assertEqual((d.mask, d.reason), (10, "incomparable"))

    def test_unknown_order_gets_no_evidence(self):
        d = self.decision(self.observations(), state_key="pro|A826-B419|span2-256|pre-guard")
        self.assertEqual((d.mask, d.pairs), (10, 0))

    def test_mismatched_times_are_not_a_pair(self):
        rows = self.observations()
        rows[0] = replace(rows[0], alternative=replace(rows[0].alternative, state_key="wrong-span"))
        d = self.decision(rows)
        self.assertEqual((d.mask, d.reason), (10, "incomparable"))

    def test_comparability_requires_positive_attestation(self):
        rows = self.observations()
        rows[0] = shadow.PairedObservation(rows[0].pair_id, rows[0].stock, rows[0].alternative)
        d = self.decision(rows)
        self.assertEqual((d.mask, d.reason), (10, "incomparable"))

    def test_route_mismatch_in_evidence_is_incomparable(self):
        rows = self.observations()
        rows[0] = replace(rows[0], alternative=replace(rows[0].alternative, mask=7))
        d = self.decision(rows)
        self.assertEqual((d.mask, d.reason), (10, "incomparable"))

    def test_inactive_or_core_zero_only_job_cannot_be_moved(self):
        d = self.decision(self.observations(), allowed_mask=11)
        self.assertEqual((d.mask, d.reason), (10, "illegal_alternative"))

    def test_out_of_bounds_stock_has_no_recommendation(self):
        d = self.decision(self.observations(), allowed_mask=7)
        self.assertEqual((d.mask, d.reason), (None, "invalid_stock"))

    def test_same_route_is_not_an_alternative(self):
        d = self.decision(self.observations(), alternative_mask=10)
        self.assertEqual((d.mask, d.reason), (10, "same_route"))

    def test_active_guard_is_never_replaced(self):
        d = self.decision(self.observations(), guard_active=True)
        self.assertEqual((d.mask, d.reason), (10, "guard_active"))

    def test_guard_drift_during_training_is_incomparable(self):
        rows = self.observations()
        rows[0] = replace(rows[0], stock=replace(rows[0].stock, guard_active=True))
        d = self.decision(rows)
        self.assertEqual((d.mask, d.reason), (10, "incomparable"))

    def test_alt_miss_cannot_be_hidden_by_fast_callback(self):
        rows = self.observations(stock_miss=True)
        rows[0] = replace(rows[0], alternative=replace(rows[0].alternative, dma_miss=True))
        d = self.decision(rows)
        self.assertEqual((d.mask, d.reason), (10, "alternative_dma_miss"))

    def test_alt_must_leave_strictly_more_than_reserved_margin(self):
        for alt in (10709, 10809, 11500):
            with self.subTest(alt=alt):
                d = self.decision(self.observations(stock=13000, alt=alt))
                self.assertEqual((d.mask, d.reason), (10, "alternative_no_headroom"))

    def test_known_safe_stock_is_not_rerouted_for_throughput(self):
        d = self.decision(self.observations(stock=10000, alt=8000))
        self.assertEqual((d.mask, d.reason), (10, "stock_not_at_risk"))

    def test_relative_hysteresis_protects_against_seemingly_plausible_gain(self):
        d = self.decision(self.observations(stock=11000, alt=10500))
        self.assertEqual((d.mask, d.reason), (10, "insufficient_savings"))

    def test_unstable_cross_pair_timing_rejects_fast_average(self):
        rows = [
            self.observation(0, 12000, 10600),
            self.observation(1, 11000, 9900),
            self.observation(2, 11800, 10400),
        ]
        for order in (rows, list(reversed(rows))):
            d = self.decision(order)
            self.assertEqual((d.mask, d.reason), (10, "insufficient_savings"))

    def test_nonfinite_timing_does_not_count_as_evidence(self):
        d = self.decision(self.observations(alt=float("nan")))
        self.assertEqual((d.mask, d.reason), (10, "incomparable"))

    def test_unrepresentably_large_counter_is_not_timing_evidence(self):
        d = self.decision(self.observations(stock=10**1000, alt=10200.25))
        self.assertEqual((d.mask, d.reason), (10, "incomparable"))

    def test_missing_observation_collection_keeps_stock(self):
        d = self.decision(None)
        self.assertEqual((d.mask, d.reason), (10, "incomparable"))

    def test_policy_parameters_cannot_weaken_release_gate(self):
        for weak in ({"deadline_us": 12000}, {"margin_us": 99}, {"min_pairs": 2}):
            with self.subTest(weak=weak):
                d = self.decision(self.observations(), **weak)
                self.assertEqual((d.mask, d.reason), (10, "invalid_policy"))


if __name__ == "__main__":
    unittest.main()
