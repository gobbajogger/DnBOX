"""Regression checks for the real replay planning CLI (no emulator needed)."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent

def plan(*args):
    reply = subprocess.run([sys.executable, "-B", str(HERE / "run.py"),
                            "--plan", *args], capture_output=True, text=True)
    if reply.returncode:
        raise AssertionError(f"Replay plan unavailable: {reply.stderr}")
    return json.loads(reply.stdout)

class OneMinuteTest(unittest.TestCase):
    def test_default_is_sixty_active_seconds(self):
        p = plan()
        self.assertEqual(p["mode"], "performance-60")
        self.assertEqual(p["window_ms"], [4500, 64500])
        self.assertEqual(p["bin_starts_ms"], [4500, 19500, 34500, 49500])
        self.assertEqual(len(p["events"]), 256)
        self.assertEqual(p["events"][:12], plan("aa")["events"])
        self.assertEqual(p["events"][-4:], [[64250, "e10033"],
                         [64270, "e2004d"], [64295, "b1407f"], [64315, "b24000"]])

    def test_only_final_controls_move_earlier(self):
        p, old = plan(), plan("performance")
        self.assertEqual(old["window_ms"], [4500, 184500])
        self.assertEqual(len(old["events"]), 736)
        self.assertEqual(p["events"][:-4], old["events"][:252])

if __name__ == "__main__":
    unittest.main()
