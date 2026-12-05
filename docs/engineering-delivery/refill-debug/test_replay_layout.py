import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from collections import namedtuple
from unittest.mock import patch


SCRIPT = Path(__file__).with_name("replay_layout.py")
Usage = namedtuple("Usage", "total used free")


class ReplayLayoutTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / "replay"
        self.kit_bytes = b'{"example": "kit manifest bytes"}\n'
        self.kit_hash = hashlib.sha256(self.kit_bytes).hexdigest()

    def command(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.root), *args],
            capture_output=True, text=True, check=False,
        )

    def setup_kit(self):
        result = self.command("init")
        self.assertEqual(result.returncode, 0, result.stderr)
        kit = self.root / "kits" / self.kit_hash
        kit.mkdir()
        (kit / "manifest.json").write_bytes(self.kit_bytes)
        return kit

    def reserve(self, run_id="a-001", *overrides):
        return self.command(
            "reserve", "--run-id", run_id, "--owner", "s1-baseline",
            "--kit-sha256", self.kit_hash, "--estimated-output-bytes", "1024",
            "--reserve-bytes", "1024", *overrides,
        )

    def test_init_creates_private_layout_and_is_idempotent(self):
        for _ in range(2):
            result = self.command("init")
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.root.stat().st_mode & 0o777, 0o700)
        self.assertEqual(
            {p.name for p in self.root.iterdir() if p.is_dir()},
            {"kits", "cache", "runs", "receipts"},
        )

    def test_init_refuses_unmanaged_nonempty_root_without_changes(self):
        self.root.mkdir()
        evidence = self.root / "original.bin"
        evidence.write_bytes(b"preserve")
        result = self.command("init")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("replay layout blocked:", result.stderr)
        self.assertEqual(list(self.root.iterdir()), [evidence])
        self.assertEqual(evidence.read_bytes(), b"preserve")

    def test_reserve_writes_isolated_manifest_referencing_one_kit(self):
        kit = self.setup_kit()
        result = self.reserve()
        self.assertEqual(result.returncode, 0, result.stderr)
        run = self.root / "runs/a-001"
        manifest = json.loads((run / "reservation.json").read_text())
        self.assertEqual(json.loads(result.stdout), manifest)
        self.assertEqual(manifest["owner"], "s1-baseline")
        self.assertEqual(manifest["run_id"], "a-001")
        self.assertEqual(manifest["kit_sha256"], self.kit_hash)
        self.assertEqual(self.root / manifest["kit_manifest"], kit / "manifest.json")
        self.assertEqual(manifest["estimated_output_bytes"], 1024)
        self.assertEqual(manifest["reserve_bytes"], 1024)
        self.assertEqual(
            {p.name for p in run.iterdir()}, {"raw", "logs", "reservation.json"}
        )
        self.assertEqual(list((run / "raw").iterdir()), [])
        self.assertEqual(list(kit.iterdir()), [kit / "manifest.json"])

    def test_reserve_fails_without_new_run_for_bad_metadata_or_space(self):
        self.setup_kit()
        cases = [
            ("../escape",), ("a-001", "--owner", "contains a slash/"),
            ("a-001", "--kit-sha256", "z" * 64),
            ("a-001", "--estimated-output-bytes", "0"),
            ("a-001", "--reserve-bytes", "-1"),
            ("a-001", "--estimated-output-bytes", str(1 << 100)),
        ]
        for args in cases:
            with self.subTest(args=args):
                result = self.reserve(*args)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(list((self.root / "runs").iterdir()), [])
        self.assertFalse((self.root / "escape").exists())

    def test_tampered_kit_rejected_before_run_creation(self):
        kit = self.setup_kit()
        (kit / "manifest.json").write_bytes(b"tampered")
        result = self.reserve()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(list((self.root / "runs").iterdir()), [])
        self.assertEqual((kit / "manifest.json").read_bytes(), b"tampered")

    def test_symlinked_ancestor_and_kit_manifest_are_not_followed(self):
        actual = self.base / "actual"
        actual.mkdir()
        link = self.base / "link"
        link.symlink_to(actual, target_is_directory=True)
        self.root = link / "replay"
        result = self.command("init")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(list(actual.iterdir()), [])
        self.root = self.base / "replay"
        kit = self.setup_kit()
        outside = self.base / "other.json"
        (kit / "manifest.json").rename(outside)
        (kit / "manifest.json").symlink_to(outside)
        self.assertEqual(self.reserve().returncode, 2)
        self.assertEqual(list((self.root / "runs").iterdir()), [])
        self.assertEqual(outside.read_bytes(), self.kit_bytes)

    def test_symlinked_runs_directory_is_rejected(self):
        self.setup_kit()
        (self.root / "runs").rmdir()
        outside = self.base / "outside"
        outside.mkdir()
        (self.root / "runs").symlink_to(outside, target_is_directory=True)
        self.assertEqual(self.reserve().returncode, 2)
        self.assertEqual(list(outside.iterdir()), [])

    def test_duplicate_run_does_not_overwrite_raw(self):
        self.setup_kit()
        self.assertEqual(self.reserve().returncode, 0)
        run = self.root / "runs/a-001"
        evidence = run / "raw/witness.bin"
        evidence.write_bytes(b"keep")
        before = (run / "reservation.json").read_bytes()
        self.assertEqual(self.reserve().returncode, 2)
        self.assertEqual(evidence.read_bytes(), b"keep")
        self.assertEqual((run / "reservation.json").read_bytes(), before)

    def test_active_reservation_blocks_overcommit_and_close_keeps_all_raw(self):
        self.setup_kit()
        from replay_layout import reserve
        from replay_space import SpaceError

        # Two independent 1400-byte reservations each fit 2000 free with a
        # 400 floor. Combined they don't, regardless of actual small fixture size.
        with patch("replay_layout.disk_usage", return_value=Usage(2000, 0, 2000)):
            reserve(self.root, "first", "s1-baseline", self.kit_hash, 1400, 400)
            with self.assertRaises(SpaceError):
                reserve(self.root, "second", "s1-baseline", self.kit_hash, 1400, 400)
            self.assertFalse((self.root / "runs/second").exists())
            witness = self.root / "runs/first/raw/witness.bin"
            witness.write_bytes(b"proof")
            bad = self.command("close", "--run-id", "first", "--owner", "not-owner",
                               "--outcome", "blocked")
            self.assertEqual(bad.returncode, 2, bad.stderr)
            self.assertEqual(list((self.root / "receipts").iterdir()), [])
            args = ("close", "--run-id", "first", "--owner", "s1-baseline",
                    "--outcome", "blocked")
            closed = self.command(*args)
            self.assertEqual(closed.returncode, 0, closed.stderr)
            receipt_path = self.root / "receipts/first.json"
            receipt = json.loads(receipt_path.read_text())
            self.assertEqual(receipt["outcome"], "blocked")
            self.assertEqual(receipt["run_id"], "first")
            self.assertEqual(receipt["kit_sha256"], self.kit_hash)
            self.assertTrue((self.root / "runs/first/reservation.json").is_file())
            self.assertEqual(witness.read_bytes(), b"proof")
            before = receipt_path.read_bytes()
            self.assertEqual(self.command(*args).returncode, 2)
            self.assertEqual(receipt_path.read_bytes(), before)
            reserve(self.root, "second", "s1-baseline", self.kit_hash, 1400, 400)

    def test_incomplete_closure_metadata_cannot_release_a_reservation(self):
        self.setup_kit()
        self.assertEqual(self.reserve("first").returncode, 0)
        path = self.root / "runs/first/reservation.json"
        manifest = json.loads(path.read_text())
        partial = {key: manifest[key] for key in (
            "schema", "run_id", "owner", "kit_sha256", "reserved_utc",
        )}
        partial["outcome"] = "finished"
        (self.root / "receipts/first.json").write_text(json.dumps(partial))
        result = self.reserve("second")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertFalse((self.root / "runs/second").exists())

    def test_parallel_admission_of_same_run_has_exactly_one_winner(self):
        self.setup_kit()
        argv = [sys.executable, str(SCRIPT), "--root", str(self.root), "reserve",
                "--run-id", "race", "--owner", "s1-baseline",
                "--kit-sha256", self.kit_hash, "--estimated-output-bytes", "1024",
                "--reserve-bytes", "1024"]
        with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as a:
            with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as b:
                a.communicate(timeout=10)
                b.communicate(timeout=10)
        self.assertEqual(sorted((a.returncode, b.returncode)), [0, 2])
        self.assertTrue((self.root / "runs/race/reservation.json").is_file())


if __name__ == "__main__":
    unittest.main()
