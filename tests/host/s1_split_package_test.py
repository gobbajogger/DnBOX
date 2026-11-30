#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Local 906-entry package checks. Arguments: Elite and Pro .fwsc files."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import add_ctl
import fm1_install
import fm1pkg_make as pm

PACKAGES = [Path(x) for x in sys.argv[1:]]
del sys.argv[1:]


class SplitPackages(unittest.TestCase):
    def test_both_models(self):
        for package in PACKAGES:
            with self.subTest(package=package):
                raw = package.read_bytes()
                product, logical = add_ctl.logical_of(raw)
                self.assertIsNone(fm1_install.package_damage(logical))
                self.assertIsNone(fm1_install.package_fdata(logical))
                pack = fm1_install.package_split_bank(logical)
                self.assertEqual(len(pack), 85380)
                self.assertEqual(pm.slotmap_of(logical), list(pm.S1_SPLIT_MAP))
                corrupt = bytearray(logical)
                corrupt[corrupt.index(pack[:pm.S1_SPLIT_SIZES[0]]) + 50] ^= 1
                with self.assertRaises(fm1_install.InstallError):
                    fm1_install.package_split_bank(corrupt)
                # Fail before the send/check path, even in loader mode.
                closed = []
                dev = SimpleNamespace(id=SimpleNamespace(text=product, loader=True),
                                      link=SimpleNamespace(close=lambda: closed.append(True)))
                up = fm1_install.Updater(None, None)
                with self.assertRaisesRegex(fm1_install.InstallError, 'verified sample backup'):
                    up.install(dev, logical, product)
                self.assertEqual(closed, [True])


if __name__ == '__main__':
    if len(PACKAGES) != 2:
        raise SystemExit('pass the two .fwsc packages')
    unittest.main(verbosity=2)
