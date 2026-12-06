import unittest

from gap_bound import bound


def event(t, core, lo, hi, pc, job, done, bad=0):
    return f"dnbox-room2,{t},{core},{lo},{hi},{pc},400,{job},{done},{bad},0,0,0,0,0,0,0,0,0"


class GapBound(unittest.TestCase):
    def setUp(self):
        self.rows = [event(100,1,-2,4,"01c00f9e",1763,1763),
                     event(200,0,0,0,"0200a0fa",1764,1763),
                     event(300,1,-4,5,"01c00f9e",1765,1765),
                     event(350,0,0,0,"0200a0fa",1766,1765)]

    def test_optimistic_brackets(self):
        self.assertEqual([s["upper_ticks"] for s in bound(self.rows,400)["spans"]], [102,54])

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            bound(self.rows + self.rows[:1],400)

    def test_partial(self):
        with self.assertRaisesRegex(ValueError,"missing"):
            bound(self.rows[:-1],400)

    def test_ambiguous(self):
        self.rows[1] = event(102,0,0,0,"0200a0fa",1764,1763)
        with self.assertRaisesRegex(ValueError,"overlapping"):
            bound(self.rows,400)
