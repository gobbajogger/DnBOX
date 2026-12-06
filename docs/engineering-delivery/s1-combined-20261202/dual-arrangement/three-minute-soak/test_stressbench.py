"""Contract tests for the stressbench release decision."""
import unittest
from compare_stress import compare
from stressbench import verdict

class VerdictTest(unittest.TestCase):
    def test_strict_limit(self):
        self.assertEqual(verdict(10809, 0, 0, 0), [])
        self.assertEqual(verdict(10810, 0, 0, 0), ["render_budget"])

    def test_each_counter_fails_independently(self):
        for result, label in [
            ((10809, 1, 0, 0), "firmware_xrun"),
            ((10809, 0, 1, 0), "guard"),
            ((10809, 0, 0, 1), "dma_refill"),
        ]:
            with self.subTest(label=label):
                self.assertEqual(verdict(*result), [label])

    def test_invalid_is_not_pass(self):
        for args in [(0, 0, 0, 0), (100, -1, 0, 0), (100, 0, 0, True)]:
            with self.assertRaises(ValueError):
                verdict(*args)

class ComparisonTest(unittest.TestCase):
    def test_equal_totals_can_hide_a_regression(self):
        def row(edges):
            return dict(valid_capture=True, board="Pro", nor_sha="nor", tape_sha="tape",
                        window_ms=[4500,64500], deadline_sha="edges", active_dma_scored=5170,
                        pcm_sha="audio", active_failed_edges=edges, peak_us=12700, xrun=2, guard=0)
        a,b=row([400,401]),row([401,402])
        self.assertEqual(compare(a,b)["new_failures"], [402])
        self.assertEqual(compare(a,b)["recovered"], [400])
        for key in ("deadline_sha","tape_sha","nor_sha","board"):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    compare(a,b | {key:"different"})
        with self.assertRaises(ValueError):
            compare(a,b | {"valid_capture":False})

if __name__ == "__main__":
    unittest.main()
