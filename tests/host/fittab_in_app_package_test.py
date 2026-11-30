#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Inspect the checked in-app FITTAB in a native firmware package."""
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from fm1_install import logical_image, package_damage, package_fittab
from fm1pkg_make import enc, sfc


def check(path):
    image = logical_image(path.read_bytes())
    assert package_damage(image) is None
    assert package_fittab(image) is None, "in-app FITTAB must have no external entry"
    header = bytearray(image[64:144])
    enc(header, 0, 80)
    typ, _, _, _, start, size = struct.unpack_from("<HHHHII", header)
    assert typ == 0 and size == 0x9D000
    flash = bytearray(image[start:start + size])
    start, end = 0x9BC00, 0x9CF00
    sfc(flash, start, end - start, 0x4000, 0x980F)
    region = flash[start:end]
    assert struct.unpack_from("<4sIII", region) == (b"FTB1", 1388, 0x0119720C, 0x0119720C)
    magic, length, crc, identity = struct.unpack_from("<4sIII", region, 16)
    assert magic == b"FTR1" and length == 4785
    assert crc == identity == zlib.crc32(region[32:32 + length])
    assert b"Bite Bass\0" in region[32:0x590]
    assert struct.unpack_from("<4I", region, 0x590) == (0x3F800000, 0x3F67CF9F, 0x3EFDFBF4, 0x3DB162C6)
    assert region[32 + length:] == b"\xff" * (end - start - 32 - length)
    print(f"{path}: logical FITTAB header and whole factory payload verified")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(f"usage: {sys.argv[0]} PACKAGE [PACKAGE ...]")
    for filename in sys.argv[1:]:
        check(Path(filename))
