import json
from pathlib import Path
import tempfile
import unittest

from dma_score import BANK_BYTES, score_dma_trace


class DmaScoreTests(unittest.TestCase):
    address = 0x01C50000

    def setUp(self):
        self.rows = [
            dict(event="dma_witness", schema=1, clock_unit="emulator_tick", cycle_ticks=8,
                 hz=2_880_000_000, abuf_address=self.address, bank_bytes=BANK_BYTES),
            dict(event="dma_epoch", epoch=1, enabled=True, geometry_ok=True,
                 address=self.address, words=BANK_BYTES // 4, prior_active_write=False),
        ]
        for seq in range(1, 4):
            tick = seq * 100
            bank = seq % 2
            self.rows.append(dict(
                event="dma_edge", epoch=1, seq=seq, geometry_ok=True, bank_bytes=BANK_BYTES,
                active_half=bank, retired_half=bank ^ 1, active_address=self.address + bank * BANK_BYTES,
                priming=seq <= 2, trace_gap=False, scheduled_tick=tick, observed_tick=tick,
                covered_bytes=BANK_BYTES if seq == 3 else 0, first_write_tick=tick - 80,
                last_write_tick=tick - 20, retired_active_write=False,
                active_fingerprint="original", retired_fingerprint="original",
            ))
        self.rows.append(dict(event="dma_end", edges=3, trace_gap=False, epoch=1, last_seq=3,
                              active_half=1, tick=310, next_scheduled_tick=400,
                              active_write=False, active_fingerprint="original"))

    def score(self):
        with tempfile.TemporaryDirectory() as directory:
            trace = Path(directory) / "dma.jsonl"
            trace.write_text("".join(json.dumps(row) + "\n" for row in self.rows))
            return score_dma_trace(trace, self.address, 3, include_failed_edges=True)

    def test_allows_partial_priming_refills(self):
        result = self.score()
        self.assertTrue(result["dma_refill_verified"])
        self.assertEqual(result["dma_scored_halves"], 1)

    def test_reports_writes_to_the_initial_active_bank(self):
        self.rows[2]["retired_active_write"] = True
        result = self.score()
        self.assertFalse(result["dma_refill_verified"])
        self.assertEqual(result["failed_edges"], [0])

    def test_detects_changed_bank_fingerprint_during_priming(self):
        self.rows[3]["retired_fingerprint"] = "changed"
        result = self.score()
        self.assertFalse(result["dma_refill_verified"])
        self.assertEqual(result["failed_edges"], [1])
