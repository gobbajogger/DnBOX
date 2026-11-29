import runpy
import unittest
from pathlib import Path

check_audio_banks = runpy.run_path(Path(__file__).with_name("audit-layout.py"))["check_audio_banks"]


class AudioBankLayoutTest(unittest.TestCase):
    def setUp(self):
        self.banks = {"abuf": (0x2000, 8192), "audio_queued": (0x1000, 4096)}

    def test_queue_mode(self):
        self.assertEqual(check_audio_banks(self.banks, 0x1000, 0x2000, True), 4096)

    def test_direct_mode(self):
        del self.banks["audio_queued"]
        self.assertEqual(check_audio_banks(self.banks, 0x1000, 0x2000, False), 0)

    def test_direct_cannot_silently_allow_queue(self):
        with self.assertRaisesRegex(ValueError, "still contains"):
            check_audio_banks(self.banks, 0x1000, 0x2000, False)

    def test_queue_cannot_touch_delay_storage(self):
        self.banks["audio_queued"] = (0x0FFC, 4096)
        with self.assertRaisesRegex(ValueError, "Invalid queued"):
            check_audio_banks(self.banks, 0x1000, 0x2000, True)

    def test_physical_banks_are_unchanged(self):
        self.banks["abuf"] = (0x2000, 4096)
        with self.assertRaisesRegex(ValueError, "Invalid physical"):
            check_audio_banks(self.banks, 0x1000, 0x2000, True)
