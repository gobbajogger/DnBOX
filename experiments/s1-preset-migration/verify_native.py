# SPDX-License-Identifier: GPL-3.0-only
"""Check every migration alias using the real firmware S1PK C reader on the host."""
import argparse
import ctypes as C
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib

from reconcile import ordered, reconcile, resolve, signature

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from pack_synthone_factory import pack  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for n in ('legacy_assets', 'legacy_commands', 'library_assets', 'library_commands', 'library_pack'):
        p.add_argument(n, type=Path)
    a = p.parse_args()
    old = ordered(a.legacy_assets, a.legacy_commands)
    full = ordered(a.library_assets, a.library_commands)
    aliases, only = reconcile(old, full)
    order = [i for i, _ in old[0]['commands']]
    if any([i for i, _ in row['commands']] != order for row in only):
        raise ValueError('nonuniform supplement commands')
    supplement, _ = pack([(r['name'], r['commands']) for r in only],
                         [('Legacy compatibility', 0, len(only), 0)], order)
    with tempfile.TemporaryDirectory() as tmp:
        dll = Path(tmp) / 's1.so'
        subprocess.run([os.environ.get('CC', 'cc'), '-shared', '-fPIC', '-O2', '-Wall', '-Wextra',
                        '-Werror', '-fsanitize=undefined', '-fno-sanitize-recover=all',
                        str(ROOT / 'firmware/src/dsp/s1pack/s1pack.c'), '-o', str(dll)], check=True)
        c = C.CDLL(str(dll))
        emit = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_float)
        c.s1pack_programs.argtypes = [C.c_void_p, C.c_uint32]
        c.s1pack_programs.restype = C.c_uint
        c.s1pack_read.argtypes = [C.c_void_p, C.c_uint, C.c_void_p, emit, C.c_void_p]
        c.s1pack_read.restype = C.c_int
        blobs = [a.library_pack.read_bytes(), supplement]
        buffers = []
        for blob, count in zip(blobs, (len(full), len(only)), strict=True):
            total, crc = struct.unpack_from('<II', blob, 12)
            assert total == len(blob) and zlib.crc32(blob[32:]) == crc
            buf = C.create_string_buffer(blob)
            assert c.s1pack_programs(buf, len(blob)) == count
            assert c.s1pack_programs(buf, len(blob) - 1) == 0
            buffers.append(buf)

        def check(row, slot, program):
            name = C.create_string_buffer(48)
            got = bytearray()

            @emit
            def record(_, i, v):
                got.extend(struct.pack('<If', i, v))

            n = c.s1pack_read(buffers[slot], program, name, record, None)
            _, wanted, bits, _ = signature(row)
            if name.value != wanted.encode() or bytes(got) != bits or n != len(row['commands']):
                raise ValueError(f'ordered preset mismatch: slot {slot}, program {program}')

        for i, row in enumerate(full):
            check(row, 0, i)
        for i, row in enumerate(old, 1):
            check(row, *aliases[i - 1])
            slot, _ = aliases[i - 1]
            try:
                resolve(aliases, i, {1 - slot: (full, only)[1 - slot]})
            except LookupError:
                pass
            else:
                raise ValueError(f'accepted missing dependency: legacy program {i}')
        assert resolve(aliases, 0, {}) is None
        print(f'PASS: {len(full)} library presets, {len(old)} legacy IDs, '
              f'{sum(len(r["commands"]) for r in full+old)} bit-exact ordered writes, '
              f'{len(old)} missing-pack refusals')
        print(f'Bytes: library {len(blobs[0])}, compatibility pack {len(supplement)}, '
              f'16-bit alias payload {len(aliases) * 2} (excludes container/transaction overhead)')
        print('SHA256:', *(hashlib.sha256(blob).hexdigest() for blob in blobs))


if __name__ == '__main__':
    main()
