import unittest
from bank_plan_readback import parse_row

class SchedulerReadback(unittest.TestCase):
    def test_preserves_five_distinct_job_costs_and_mask(self):
        self.assertEqual(parse_row("dnbox-plan-cost,14139082881,361,184832,2094079,10,209,415,926,1108,75"),
                         (14139082881,361,184832,2094079,10,(209,415,926,1108,75)))

    def test_invalid_route_and_truncated_costs_rejected(self):
        for suffix in ("32,1,2,3,4,5","10,1,2,3,4"):
            with self.subTest(suffix=suffix),self.assertRaises(ValueError):
                parse_row("dnbox-plan-cost,1,361,184832,0,"+suffix)

class PlanCost(unittest.TestCase):
    def test_mix_order_matters_even_with_equal_job_estimates(self):
        from bank_plan_readback import plan_cost
        self.assertEqual(plan_cost(10,(16,16,16,16,16)),273)
        self.assertEqual(plan_cost(6,(16,16,16,16,16)),289)
