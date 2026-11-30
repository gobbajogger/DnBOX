#!/usr/bin/env python3
"""Compose this display candidate while preserving the published loader and data.

This writes local candidate files only. The native package supplies the new app;
the pinned published 0.0.31 package supplies every other region.
"""
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools"))
import add_ctl as ctl
import package_nightly as pn
from fm1_rescue import package_flash_image

PUBLISHED = {
    "elite": "e1234af807acd0c8720197359b4c469db00bc07cf1afb1b7210f83c45f93e840",
    "pro": "c4c6d240e0526d6173c972d71263d9f0b2256027ab69a4ea2d994503fc1a120f",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sections(logical):
    count = struct.unpack_from("<H", ctl._dec(logical[:64]), 8)[0]
    result = {}
    for i in range(count):
        entry = ctl._dec(logical[64 + i * 80:64 + (i + 1) * 80])
        offset, size = struct.unpack_from("<II", entry, 8)
        result[entry[64:80].split(b"\0")[0].decode()] = logical[offset:offset + size]
    return result


def main():
    if not __debug__:
        raise RuntimeError("Package verification requires Python assertions; omit -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=PUBLISHED)
    parser.add_argument("published", type=Path)
    parser.add_argument("native", type=Path)
    parser.add_argument("emulated", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    raw = args.published.read_bytes()
    if digest(raw) != PUBLISHED[args.model]:
        raise ValueError("published package does not match its recorded pin")
    product, logical, state = pn._package(raw, args.model, "0.0.31")
    before = bytes(state["area"])
    controller = ctl.controller_of(logical)
    original = pn.inspect(raw, args.model, digest(controller), len(controller), "0.0.31")
    native = args.native.read_bytes()
    _, native_logical, native_state = pn._package(native, args.model, "0.0.31")
    expected = native_state["area"][0x120:0x120 + ctl.CODE_MAX]
    old_sections, new_sections = sections(logical), sections(native_logical)
    assert old_sections.keys() == new_sections.keys()
    for name in old_sections.keys() - {"flash.bin", "ota.bin"}:
        assert old_sections[name] == new_sections[name], name
    state["area"][0x120:0x120 + ctl.CODE_MAX] = expected
    result = ctl.fwsc_of(ctl._close(state), product)
    checked = pn.inspect(result, args.model, digest(controller), len(controller), "0.0.31")
    _, final_logical, final = pn._package(result, args.model, "0.0.31")
    assert len(result) == len(raw)
    assert final["area"][0x120:0x120 + ctl.CODE_MAX] == expected
    for start, end in ((4, 32), (36, 0x120), (0x120 + ctl.CODE_MAX, len(before))):
        assert final["area"][start:end] == before[start:end]
    for name, data in old_sections.items():
        if name != "flash.bin":
            assert sections(final_logical)[name] == data, name
    # This is the protected flash image executed in the paired timing trials.
    assert package_flash_image(result) == package_flash_image(args.emulated.read_bytes())
    receipt = {
        "published": original,
        "candidate": checked,
        "native_package_sha256": digest(native),
        "app_region_sha256": digest(expected),
        "preserved_sections_sha256": {name: digest(data) for name, data in old_sections.items()
                                       if name != "flash.bin"},
        "controller_preserved": True,
        "matches_emulated_flash": True,
        "hardware_tested": False,
        "catalog_updated": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    ctl.write_package(args.output, result)
    args.output.with_suffix(".json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(args.model, digest(result), len(result), "preserved loader, controller, fonts and data")


if __name__ == "__main__":
    main()
