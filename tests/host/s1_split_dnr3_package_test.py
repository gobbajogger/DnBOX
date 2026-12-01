#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""906 split bank + DNR3 FDATA packages (owner 2026-12-02: slot 3 24 KiB, FL_FDATA 0xB9000-0xBB000).
Arguments: Elite and Pro .fwsc files of that layout. The old S1_SPLIT_MAP packages keep
tests/host/s1_split_package_test.py."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import add_ctl
import fm1_install
import fm1pkg_make as pm
import package_nightly

PACKAGES = [Path(x) for x in sys.argv[1:]]
del sys.argv[1:]
MODELS = {'SMK-37 Elite_900': 'elite', 'SMK-37 Pro_900': 'pro'}


class SplitDnr3Packages(unittest.TestCase):
    def test_both_models(self):
        for package in PACKAGES:
            with self.subTest(package=package):
                raw = package.read_bytes()
                product, logical = add_ctl.logical_of(raw)
                self.assertIsNone(fm1_install.package_damage(logical))
                self.assertEqual(pm.slotmap_of(logical), pm.SLOTMAP['smk37'])
                self.assertNotEqual(pm.slotmap_of(logical), list(pm.S1_SPLIT_MAP))
                fd = fm1_install.package_fdata(logical)
                self.assertEqual(len(fd), pm.FDATA_SIZE)
                self.assertTrue(pm.valid_fdata(fd))
                pack = fm1_install.package_split_bank(logical)
                self.assertEqual(len(pack), 85380)
                pm.s1_split_images(pack)                     # authenticates S1_SPLIT_SHA256
                self.assertEqual(fm1_install.split_bank_map(logical), tuple(pm.SLOTMAP['smk37']))
                package_nightly._package(raw, MODELS[product])
                # a FDATA region that would hit the bank is refused (in-process patch only)
                for lo, hi in ((0xF2000, 0xF4000), (0xD4000, 0xD6000)):
                    with patch.object(pm, 'FDATA_LO', lo), patch.object(pm, 'FDATA_HI', hi):
                        with self.assertRaises(fm1_install.InstallError):
                            fm1_install.package_split_bank(logical)
                corrupt = bytearray(logical)
                corrupt[corrupt.index(pack[:pm.S1_SPLIT_SIZES[0]]) + 50] ^= 1
                with self.assertRaises(fm1_install.InstallError):
                    fm1_install.package_split_bank(corrupt)
                closed = []
                dev = SimpleNamespace(id=SimpleNamespace(text=product, loader=True),
                                      link=SimpleNamespace(close=lambda: closed.append(True)))
                with self.assertRaisesRegex(fm1_install.InstallError, 'verified sample backup'):
                    fm1_install.Updater(None, None).install(dev, logical, product)
                self.assertEqual(closed, [True])


if __name__ == '__main__':
    if len(PACKAGES) != 2:
        raise SystemExit('pass the two .fwsc packages')
    unittest.main(verbosity=2)
