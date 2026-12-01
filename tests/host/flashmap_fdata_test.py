#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""FL_FDATA (the DNR3 Remote code at the end of user sample slot 3; owner 2026-12-02 00:24 "Use slot 3
space"): the flash map gate, the package slot map and slots.c agree.

FL_FDATA is FL_FDATA_LO 0xB9000 .. FL_FDATA_HI 0xBB000 (= FL_SMPV_HI), whole sectors, FL_FDATA_SIZE
0x2000. Slots 1/2/3 keep their start offsets, slot 1 (80 KiB) and slot 2 (120 KiB) keep their full
sizes, and slot 3 (24 KiB) ends where FL_FDATA starts."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HDR = ROOT / "firmware/hal/fm1_flash_map.h"
STORAGE = ROOT / "firmware/src/storage.c"
sys.path.insert(0, str(ROOT / "tools"))
import fm1pkg_make  # noqa: E402


def with_region(lo, hi, size=0x2000):
    src = HDR.read_text()
    for name, v in (("FL_FDATA_SIZE", size), ("FL_FDATA_LO", lo), ("FL_FDATA_HI", hi)):
        src, k = re.subn(r"(#define " + name + r"\s+)0x[0-9A-Fa-f]+u", lambda m: f"{m.group(1)}0x{v:08X}u", src)
        assert k == 1, name
    return src


def gate(src):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "fm1_flash_map.h"
        p.write_text(src)
        r = subprocess.run([sys.executable, str(ROOT / "tools/gate_flashmap.py"), str(p), str(STORAGE)],
                           capture_output=True, text=True)
        return r.returncode, r.stdout


class FData(unittest.TestCase):
    def test_current_header(self):
        rc, out = gate(HDR.read_text())
        self.assertEqual(rc, 0, out)
        self.assertEqual(fm1pkg_make.fdata_size(HDR), 0x2000)
        self.assertEqual(fm1pkg_make.fdata_region(HDR), (0xB9000, 0xBB000))
        self.assertEqual(fm1pkg_make.SLOTMAP["smk37"],
                         [(0xC2000, 0x14000), (0xD6000, 0x1E000), (0xB3000, 0x6000)])
        self.assertIn(tuple(fm1pkg_make.SLOTMAP["smk37"]), fm1pkg_make.SLOTMAP_ALLOWED)
        self.assertIn("sample slot 2: 0xd6000-0xf3fff, 120 KiB", out)
        self.assertIn("sample slot 3: 0xb3000-0xb8fff, 24 KiB", out)
        self.assertIn("DNR3 FL_FDATA: 8 KiB at 0xb9000-0xbafff", out)
        # FDATA is clear of the 906 bank extents (head 0xE3000-0xF4000, tail 0xD2000-0xD6000)
        self.assertFalse(fm1pkg_make._hits_bank(0xB9000, 0xBB000))
        self.assertTrue(fm1pkg_make._hits_bank(0xF2000, 0xF4000))

    def test_regions(self):
        for lo, hi, size, ok in [(0xB9000, 0xBB000, 0x2000, True), (0xBA000, 0xBB000, 0x1000, True),
                                 (0xB9000, 0xBA000, 0x1000, False),   # not the top of FL_SMPV
                                 (0xB9000, 0xBB000, 0x1000, False),   # size disagrees
                                 (0xB3000, 0xBB000, 0x8000, False)]:  # leaves slot 3 nothing
            with self.subTest(lo=hex(lo), hi=hex(hi)):
                rc, out = gate(with_region(lo, hi, size))
                self.assertEqual(rc == 0, ok, out)

    def test_slots_c_follows_the_region(self):
        s = (ROOT / "firmware/src/app/slots.c").read_text()
        self.assertIn("#define SMP_SLOT2_SIZE 0x1E000u", s)
        self.assertIn("#define SMP_SLOT3_SIZE 0x6000u", s)
        self.assertRegex(s, r"#define SMP_USER_OFF\(k\) \(\(k\) == 0u \? 0xC2000u : \(k\) == 1u \? 0xD6000u : 0xB3000u\)")
        self.assertIn("SMP_USER_OFF(1u) + SMP_USER_SIZE(1u) == FL_SMP_HI", s)
        self.assertIn("SMP_USER_OFF(2u) + SMP_USER_SIZE(2u) == FL_FDATA_LO", s)
        h = HDR.read_text()
        self.assertRegex(h, r"#define FL_FDATA_LO\s+0x000B9000u")
        self.assertRegex(h, r"#define FL_FDATA_HI\s+0x000BB000u")


if __name__ == "__main__":
    unittest.main(verbosity=1)
