#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Default SMK release geometry omits the old pack but keeps compact Synth One."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import build
import fm1_install
import fm1pkg_make as pm


class RetiredFactory(unittest.TestCase):
    def test_full_break_slot_and_no_fdata(self):
        self.assertEqual(pm.FDATA_SIZE, 0)
        self.assertEqual(pm.SLOTMAP["smk37"],
                         [(0xC2000, 0x14000), (0xD6000, 0x1E000), (0xB3000, 0x8000)])
        with patch.object(build, "BOARD", "smk37", create=True):
            with patch.object(build, "fdata_payload", side_effect=AssertionError("unneeded pack")):
                self.assertIsNone(build.fdata_image())
        image = fm1_install.logical_image(pm.ufw(bytes(0x9d000), bytes(3000), "SMK-37 Pro_900"))
        self.assertIsNone(fm1_install.package_damage(image))
        self.assertIsNone(fm1_install.package_fdata(image))

    def test_compact_engine_remains_selected(self):
        for model in ("elite", "pro"):
            self.assertTrue(build.native_compact_synthone("smk37", model, None))
        self.assertFalse(build.native_compact_synthone("smk37", "pro", "0"))
        self.assertFalse(build.native_compact_synthone("fm1", "pro", None))


if __name__ == "__main__":
    unittest.main(verbosity=2)
