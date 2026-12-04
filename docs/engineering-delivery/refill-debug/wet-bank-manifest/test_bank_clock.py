import unittest
from bank_clock import expected_flips
class DMAClock(unittest.TestCase):
    def test_exact_672_when_dma_arms_earlier(self):
        self.assertEqual(expected_flips(2018654166,24480002084),672)
    def test_exact_671_when_dma_arms_later(self):
        self.assertEqual(expected_flips(2032873088,24480000005),671)
    def test_truncated_guest_does_not_count(self):
        with self.assertRaises(ValueError): expected_flips(2018654166,24460000000)
    def test_too_late_dma_arm_is_not_a_full_trace(self):
        with self.assertRaises(ValueError): expected_flips(10_000_000_000,24480002084)
