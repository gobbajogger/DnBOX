# SPDX-License-Identifier: GPL-3.0-only
import runpy
import unittest
from pathlib import Path

watch = runpy.run_path(Path(__file__).with_name("guard-watch.py"))
correlate = watch["correlate"]
ADDR = {16: "activations", 18: "quiet", 20: "render_us", 22: "average_q8"}
MS = watch["TICKS_PER_MS"]


def store(tick, addr, val, core=0):
    return f"store {tick} {core} {addr:x} {val} 0 0 0"


class GuardWatchTest(unittest.TestCase):
    def setUp(self):
        self.rows = [{"event": "dma_edge", "seq": i, "scheduled_tick": i * MS}
                     for i in range(1, 4)]
        self.rows.append({"event": "dma_end", "tick": 4 * MS})
        self.logs = [store(MS // 2, 18, watch["FULL"]),
                     store(MS + 10, 22, 16803),
                     store(MS + 11, 16, 1),
                     store(MS + 12, 20, 11010),
                     store(2 * MS + 1, 18, watch["SHED"])]

    def test_open_interval_and_physical_edge(self):
        r = correlate(self.rows, self.logs, ADDR, [1, 3], 1)
        self.assertEqual(r["watch_events"][1]["physical_next_edge"], 2)
        self.assertEqual(r["watch_events"][1]["trigger_render_us"], 11010)
        self.assertEqual(r["watch_events"][1]["average_q8"], 16803)
        self.assertEqual(r["failed_edges_during_shed"], 1)
        self.assertEqual(r["shed_intervals_ms"], [[2.0, 4.0]])

    def test_end_of_shedding(self):
        r = correlate(self.rows, self.logs + [store(3 * MS, 18, watch["FULL"])],
                      ADDR, [3], 1)
        self.assertEqual(r["failed_edges_during_shed"], 0)
        self.assertEqual(r["shed_intervals_ms"], [[2.0, 3.0]])

    def test_missing_full_shot_writes_rejected(self):
        with self.assertRaises(ValueError):
            correlate(self.rows, [], ADDR, [1], 1)

    def test_bad_writer_rejected(self):
        with self.assertRaises(ValueError):
            correlate(self.rows, [store(1, 18, watch["SHED"], core=1)], ADDR, [], 0)


if __name__ == "__main__":
    unittest.main()
