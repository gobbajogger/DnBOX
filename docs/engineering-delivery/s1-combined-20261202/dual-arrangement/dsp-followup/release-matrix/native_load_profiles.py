#!/usr/bin/env python3
"""Read native end-state and peak-hold evidence for the selected-idle and wet #627 cases."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import zlib

from audit import LOAD_CASES, WET_PAIR_CASES, profiled_load_ok


def read_evidence(layout, elf, ram, nm):
    (part, kind, status, arp, prog, params, voices, pool, gate, root, stage,
     voice_size, count, rv_on, rv_mix, dl_on, dl_mix) = struct.unpack("<17I", layout)
    if (not part or not voice_size or count != 6 or kind >= part or status >= part
            or arp >= part or prog + 2 > part or pool + 4 > part
            or max(gate + 4, root + 1, stage + 1) > voice_size
            or voices + voice_size * count > part
            or params + 4 * (1 + max(rv_on, rv_mix, dl_on, dl_mix)) > part):
        raise ValueError("inconsistent native layout")
    regions = {"original_bass": 2 * part, "eng_hit_ms": 88, "eng_peak": 10, "nloops": 4}
    symbols = {}
    for line in subprocess.check_output([nm, "-S", elf], text=True).splitlines():
        fields = line.split()
        if len(fields) == 4 and fields[3] in regions:
            name = fields[3]
            off, size = int(fields[0], 16) - 0x01c00000, int(fields[1], 16)
            if name in symbols or size != regions[name] or off < 0 or off + size > len(ram):
                raise ValueError(f"inconsistent ELF/RAM symbol: {name}")
            symbols[name] = ram[off:off + size]

    arena = symbols["original_bass"]
    lanes = []
    for i in range(2):
        b = arena[i * part:(i + 1) * part]
        lane = dict(kind=b[kind], status=struct.unpack_from("<b", b, status)[0])
        if lane["kind"] == 2:
            held, active = [], 0
            for v in range(voices, voices + voice_size * count, voice_size):
                if b[v + stage]:
                    active += 1
                    if struct.unpack_from("<f", b, v + gate)[0] > 0:
                        held.append(struct.unpack_from("<b", b, v + root)[0])
            effects = [struct.unpack_from("<f", b, params + 4 * index)[0]
                       for index in (rv_on, rv_mix, dl_on, dl_mix)]
            lane.update(arp_on=b[arp], program=1 + struct.unpack_from("<H", b, prog)[0],
                        roots=sorted(held), active_voices=active,
                        pool_bytes=struct.unpack_from("<i", b, pool)[0],
                        room_on=effects[0], room_mix=effects[1],
                        delay_on=effects[2], delay_mix=effects[3])
        lanes.append(lane)
    hits = struct.unpack("<22I", symbols["eng_hit_ms"])
    return dict(lanes=lanes,
                peak_909_808_A_B_BREAK=list(struct.unpack("<5H", symbols["eng_peak"])),
                triggered_909_808=[sum(bool(t) for t in hits[i:i + 11]) for i in (0, 11)],
                loops=struct.unpack("<I", symbols["nloops"])[0])


def verify_project_seed(obj, seed):
    if len(seed) != 1048576:
        raise ValueError("expected exact staged 1-MiB seed NOR")
    at=0
    for i in range(7):
        n,=struct.unpack_from("<I",obj,at); at+=4
        if n>3840 or at+n>len(obj):
            raise ValueError("malformed stored project object")
        payload=obj[at:at+n]; at+=n
        offset=0x9d000+i*8192
        if n:
            hdr=struct.pack("<IHH5I",0x30583058,i,0,1,n,zlib.crc32(payload),0xffffffff,0xffffffff)
            if (seed[offset:offset+32] != hdr+struct.pack("<I",zlib.crc32(hdr)) or
                    seed[offset+256:offset+256+n] != payload):
                raise ValueError("staged NOR does not contain pinned project object")
        elif seed[offset:offset+4] != b"\xff"*4:
            raise ValueError("unexpected staged project object")
    if at != len(obj):
        raise ValueError("trailing bytes in staged project objects")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("layout", type=Path, help="68-byte native target-layout.bin from the same build ABI")
    p.add_argument("elf", type=Path)
    p.add_argument("ram", type=Path, help="terminal RAM from the pinned, strict phase-zero replay")
    p.add_argument("--case", required=True, choices=sorted(LOAD_CASES))
    p.add_argument("--project", type=Path, help="exact wet pair project object from staged fixture")
    p.add_argument("--seed-nor", type=Path, help="unmodified 1-MiB NOR supplied to native runner")
    p.add_argument("--nm", default=os.environ.get("DNBOX_NM", "nm"))
    a = p.parse_args()
    try:
        result = read_evidence(a.layout.read_bytes(), a.elf, a.ram.read_bytes(), a.nm)
        result["load_verified"] = True
        programs = [627,0] if a.case == "p627-wet-chi" else [827,827]
        expected_digest = None
        if a.case in WET_PAIR_CASES:
            programs,expected_digest = WET_PAIR_CASES[a.case]
            if a.project is None or a.seed_nor is None:
                raise ValueError("missing exact staged project object or NOR")
            obj,seed=a.project.read_bytes(),a.seed_nor.read_bytes()
            if hashlib.sha256(obj).hexdigest() != expected_digest:
                raise ValueError("incorrect staged wet pair project object")
            verify_project_seed(obj,seed)
            result["project_object_sha256"] = expected_digest
            result["seed_nor_sha256"] = hashlib.sha256(seed).hexdigest()
        result["load_verified"] = profiled_load_ok(result, LOAD_CASES[a.case], programs, expected_digest)
    except (OSError, ValueError, KeyError, struct.error, subprocess.CalledProcessError) as e:
        p.error(str(e))
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0 if result["load_verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
