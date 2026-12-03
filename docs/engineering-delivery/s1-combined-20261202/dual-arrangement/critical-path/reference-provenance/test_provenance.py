from dataclasses import replace
import unittest
from provenance import *


def receipt():
    p = PERIOD
    e = Event(2, 255, 0, "note_on", "91 30 58")
    r = Receipt("fixture-sha", "pro", "elf-sha", "runner-sha", "schema-sha", 0, 8500,
                360, False, (), True, 0, 0, 7, 4, 8192, "a"*64, "b"*64,
                (Window(2, 2, 2*p+8, 2*p+100, 2*p+110, 3*p+7, "c"*16, "c"*16),
                 Window(3, 3, 3*p+8, 3*p+100, 3*p+110, 4*p+7, "d"*16, "d"*16)),
                (Observed(e, 2*p+55),))
    return r, (e,), ("fixture-sha", "pro", "elf-sha", "runner-sha", "schema-sha", 0, 8500)


class Provenance(unittest.TestCase):
    def test_valid(self):
        r, e, i = receipt()
        self.assertTrue(require_exact(r, r, e, reference_id=i, candidate_id=i, minimum_edges=4))

    def test_faster_only_cannot_pass_even_with_same_hashes(self):
        r, e, i = receipt()
        for faster in (replace(r, clock=480), replace(r, reference_only=True),
                       replace(r, overrides=("guard_off",))):
            with self.subTest(faster=faster):
                with self.assertRaisesRegex(ValueError, "diagnostic"):
                    require_exact(faster, r, e, reference_id=i, candidate_id=i, minimum_edges=4)

    def test_event_after_callback_rejected(self):
        r, e, i = receipt()
        with self.assertRaisesRegex(ValueError, "timestamp"):
            validate(replace(r, events=(Observed(e[0], 3*PERIOD+55),)),
                     e, identity=i, minimum_edges=4)

    def test_same_event_wrong_frame_rejected(self):
        r, e, i = receipt()
        with self.assertRaisesRegex(ValueError, "schedule"):
            validate(replace(r, events=(Observed(replace(e[0], frame=256), r.events[0].tick),)),
                     e, identity=i, minimum_edges=4)

    def test_wrong_active_bank_rejected(self):
        r, e, i = receipt()
        w = replace(r.windows[1], next_active_fp="e"*16)
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            validate(replace(r, windows=(r.windows[0], w)), e, identity=i, minimum_edges=4)

    def test_shot_end_not_completed_callback(self):
        r, e, i = receipt()
        w = replace(r.windows[1], snapshot=r.windows[1].next_edge+100)
        with self.assertRaisesRegex(ValueError, "aligned"):
            validate(replace(r, windows=(r.windows[0], w)), e, identity=i, minimum_edges=4)


if __name__ == "__main__":
    unittest.main()
