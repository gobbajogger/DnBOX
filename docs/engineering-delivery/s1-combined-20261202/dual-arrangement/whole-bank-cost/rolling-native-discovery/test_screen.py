import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from screen import evaluate, sha

class ReceiptTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.run_dir = Path(self.tmp.name)
        self.case = {"case":"p827-chi", "model":"pro", "min_halves":5, "duration_ms":100}
        (self.run_dir / "ram.bin").write_bytes(b"ram")

    def complete(self):
        for n in ("dma.jsonl", "dac.s16le"):
            (self.run_dir / n).write_bytes(b"synthetic")
        (self.run_dir / "load.json").write_text('{"load_verified":true}')
        (self.run_dir / "metrics.json").write_text(json.dumps(
            dict(peak_us=10000, guard_activations=0, firmware_xruns=0)))
        return dict(dma_refill_verified=True, dma_scored_halves=5,
                    witness_end_tick=288000000, witness_clock_hz=2880000000,
                    dma_failed_edge_count=0, raw_pcm_sha256=sha(self.run_dir / "dac.s16le"),
                    raw_dma_sha256=sha(self.run_dir / "dma.jsonl"))

    def test_ram_only(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            evaluate(self.run_dir, self.case, {})

    def test_missing_witness(self):
        strict = self.complete()
        (self.run_dir / "dma.jsonl").unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            evaluate(self.run_dir, self.case, strict)

    def test_wrong_witness_hash(self):
        strict = self.complete()
        (self.run_dir / "dma.jsonl").write_text("wrong")
        with self.assertRaisesRegex(ValueError, "bind"):
            evaluate(self.run_dir, self.case, strict)

    def test_synthetic_discovery_only_and_one_bad_edge_fails(self):
        strict = self.complete()
        receipt = evaluate(self.run_dir, self.case, strict)
        self.assertEqual(receipt["classification"], "discovery-only")
        self.assertTrue(receipt["meets_screen_bar"])
        strict.update(dma_failed_edge_count=1, dma_refill_verified=False)
        failure = evaluate(self.run_dir, self.case, strict)
        self.assertTrue(failure["dma_witness_complete"])
        self.assertFalse(failure["dma_refill_verified"])
        self.assertFalse(failure["meets_screen_bar"])

    def test_reject_inconsistent_or_nonboolean_status(self):
        strict = self.complete()
        for status, bad in ((True, 1), (False, 0), (1, 0), (None, 0)):
            with self.subTest(status=status, bad=bad), self.assertRaises(ValueError):
                evaluate(self.run_dir, self.case,
                         dict(strict, dma_refill_verified=status, dma_failed_edge_count=bad))

    def test_reject_truncated_ticks_despite_scorer_flag_and_matching_hashes(self):
        strict = self.complete()
        strict["witness_end_tick"] -= 1
        with self.assertRaisesRegex(ValueError, "elapsed"):
            evaluate(self.run_dir, self.case, strict)

    def test_cli_keeps_failed_receipt_not_raw_work_directory(self):
        source = self.run_dir / "source"
        source.mkdir()
        (source / "ram.bin").write_bytes(b"ram")
        self.run_dir, parent = source, self.run_dir
        strict = self.complete()
        strict.update(dma_refill_verified=False, dma_failed_edge_count=1)
        stage = parent / "stage"
        stage.write_text("#!/bin/sh\nexit 0\n")
        replay = parent / "replay"
        replay.write_text(f'#!/bin/sh\ncp "{source}"/* "$1"/\n')
        for tool in (stage, replay):
            tool.chmod(0o700)
        strict_tool = parent / "strict.py"
        strict_tool.write_text("print(" + repr(json.dumps(strict)) + ")\n")
        case = parent / "case.json"
        case.write_text(json.dumps(dict(self.case, phase_ms=0, **{
            k + "_sha256": sha(stage) for k in ("elf", "runner", "fixture")
        })))
        receipt = parent / "receipt.json"
        args = [sys.executable, str(Path(__file__).with_name("screen.py")),
                "--case", str(case), "--stage", str(stage), "--replay", str(replay),
                "--strict", str(strict_tool), "--scorer", str(stage), "--abuf", "0x0",
                "--scratch", str(parent), "--output", str(receipt)]
        for key in ("elf", "runner", "fixture"):
            args.extend(("--" + key, str(stage)))
        subprocess.run(args, check=True, capture_output=True)
        saved = json.loads(receipt.read_text())
        self.assertTrue(saved["dma_witness_complete"])
        self.assertFalse(saved["dma_refill_verified"])
        self.assertFalse(saved["meets_screen_bar"])
        self.assertEqual(list(parent.glob("dnbox-discovery-*")), [])

if __name__ == "__main__":
    unittest.main()
