#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Verify ticket retagging on native factory split-bank packages."""
import hashlib
import struct
import sys
from pathlib import Path

source = Path(sys.argv[1]).resolve()
build_dir = Path(sys.argv[2]).resolve()
out = Path(sys.argv[3]).resolve()
sys.path.insert(0, str(source / "tools"))
from fm1pkg_make import enc
from recover_tag import stamp_fwsc, _decode, CANARY

def entries(raw):
    lg = b"".join(raw[i*48:i*48+47] for i in range(20)) + raw[960:]
    h = bytearray(lg[:64]); enc(h,0,64)
    count = struct.unpack_from("<H", h,8)[0]
    result = {}
    for i in range(count):
        e = bytearray(lg[64+80*i:64+80*(i+1)])
        enc(e,0,80)
        kind = struct.unpack_from("<H",e)[0]
        off,n = struct.unpack_from("<II",e,8)
        assert kind not in result
        result[kind] = lg[off:off+n]
    return result

for model,board in [("elite","smk37-elite"),("pro","smk37")]:
    b = build_dir / f"split-ticket-{model}"
    raw = (b/f"x0x-{board}.fwsc").read_bytes()
    expected = (b/board/"loader/loader.bin").read_bytes()
    original = entries(raw)
    assert set(original).issuperset({0,100,104,105})
    assert _decode(original[100]) == expected and expected.endswith(CANARY)
    for n in range(4):
        t = hashlib.sha256(f"offline fixture {model} {n}".encode()).digest()
        stamped = stamp_fwsc(raw,t)
        modified = entries(stamped)
        assert len(stamped) == len(raw) and modified.keys() == original.keys()
        for k,v in original.items():
            if k != 100: assert v == modified[k], k
        assert _decode(modified[100]) == expected[:-32] + t
        try:
            stamp_fwsc(stamped,t)
        except ValueError:
            pass
        else:
            raise AssertionError("unapproved second stamp")
    (out/f"{model}-ticket.fwsc").write_bytes(stamped)
    print("PASS",model,"compiled trailer + four isolated tickets; every non-loader entry is identical")
